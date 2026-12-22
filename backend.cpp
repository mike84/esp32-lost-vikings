#include "rg_system.h"
#include "render_v2.h"
#include "v2_ui.h"
#include "v2_gamestate.h"
#include "v2_coop.h"
#include "v2_snes_sound.h"
#include <atomic>
#include <cstdlib>
#include <cstring>

static rg_surface_t *frame;
extern uint8_t **lv_route;
extern uint8_t *v2_vga,v2_dac_shadow[],v2_vga_pan;
extern uint32_t v2_vga_crtc;
myDrawInfoS_v2 *myDrawInfo_v2;
SDL_Window *myWindow_v2;
bool need_quit,g_debug_mode,v2_replay_drain_in_loop;
const char *v2_replay_drain_site;
int g_v2only_max_frames;
uint16_t input_keys,input_keys_v2,g_last_sub12352_new_keydowns;
std::atomic<uint16_t> sdl_input_press_edges;
std::atomic<uint64_t> v2_tick_wait_ticks;
V2Options v2_options;
V2Coop g_coop;
int g_v2_coop_players=1;
thread_local uint16_t g_v2_exec_obj=0xffff;
uint16_t v2_coop_held[V2_COOP_MAX];
std::atomic<uint16_t> v2_coop_press[V2_COOP_MAX];
int v2_coop_owner(uint16_t){return 0;}
bool v2_net_active(){return false;}
bool v2_net_synced(){return false;}
void v2_net_send_hash(int,uint32_t){}
void v2_options_ensure_loaded(){}
int v2_wide_view_width(){return 320;}
#ifndef LV_HOST
uint32_t SDL_GetTicks(){return uint32_t(rg_system_timer()/1000);}
#endif
uint64_t SDL_GetPerformanceCounter(){return rg_system_timer();}
void SDL_Delay(uint32_t ms){if(ms) rg_task_delay(ms);}
void v2_only_clean_exit(const char*){rg_system_exit();}
bool v2_vsync_wait_game(){return false;}
void v2_flip_notify(){
    static int64_t last;
    int64_t now=rg_system_timer();
    if(now-last<25000 || !rg_display_sync(false)) return;
    last=now;
    uint16_t pal[256];
    for(int i=0;i<256;i++){
        auto c=v2_dac_shadow+3*i;
        pal[i]=((c[0]>>1)<<11)|(c[1]<<5)|(c[2]>>1);
    }
    auto dst=(uint16_t*)frame->data;
    for(int y=0;y<240;y++){
        unsigned base=y<176 ? (v2_vga_crtc+y*86)*4+v2_vga_pan : (y-176)*344;
        for(int x=0;x<320;x++) *dst++=pal[v2_vga[(base+x)&0x3ffff]];
    }
    rg_display_submit(frame,0);
    rg_system_tick(0);
}

uint8_t sdl_spec_get(uint16_t){return 0;}
uint8_t sdl_spec_state_get(uint16_t){return 0;}
void sdl_spec_snapshot_take(){}
extern bool lv_audio_init();
bool lv_inventory_open=false;
static uint16_t action_menu(){
    const rg_gui_option_t options[]={
        {0,"Resume",nullptr,RG_DIALOG_FLAG_NORMAL,nullptr},
        {0x40,"Use item",nullptr,RG_DIALOG_FLAG_NORMAL,nullptr},
        {0x2000,"Inventory",nullptr,RG_DIALOG_FLAG_NORMAL,nullptr},
        {0x1000,"DOS Esc",nullptr,RG_DIALOG_FLAG_NORMAL,nullptr},
        RG_DIALOG_END
    };
    rg_display_sync(true);
    auto result=rg_gui_dialog("Paused",options,0);
    return result==RG_DIALOG_CANCELLED ? 0 : uint16_t(result);
}
extern "C" {
void lv_run(uint8_t*);


void v2_input_tick_12352(){
    uint32_t k=rg_input_read_gamepad();
    static int64_t start_at=-1, reset_at=-1;
    static uint32_t consumed;
    consumed &= k;
    k &= ~consumed;
    const int64_t now=rg_system_timer();
    uint16_t bits=0;
    if(k&RG_KEY_LEFT) bits|=0x200;
    if(k&RG_KEY_RIGHT) bits|=0x100;
    if(k&RG_KEY_UP) bits|=0x800;
    if(k&RG_KEY_DOWN) bits|=0x400;
    if(k&RG_KEY_SELECT) bits|=0x80;
    if(k&RG_KEY_L) bits|=0x20;
    if(k&RG_KEY_R) bits|=0x10;
    if(k&RG_KEY_A) bits|=0x8000;
    if(k&RG_KEY_B) bits|=lv_inventory_open ? 0x2000 : 0x4000;
    if(k&RG_KEY_MENU){
        if(reset_at<0) reset_at=now;
    }else if(reset_at>=0){
        if(now-reset_at<750000) bits|=0x80;
        reset_at=-1;
    }
    if(k&RG_KEY_START){
        if(start_at<0) start_at=now;
    }else if(start_at>=0 && now-start_at<500000){
        bits|=0x20;
        start_at=-1;
    }
    if(start_at>=0 && now-start_at>=500000){
        start_at=reset_at=-1;
        bits=lv_inventory_open ? 0x2000 : action_menu();
        consumed=rg_input_read_gamepad() & (RG_KEY_A|RG_KEY_B|RG_KEY_START|RG_KEY_MENU|RG_KEY_L|RG_KEY_R);
    }
    sdl_input_press_edges=bits&~input_keys;
    v2gs(v2_vm_get_shadow_ds()).input_accum(bits);

    input_keys=input_keys_v2=bits;
}

int v2_replay_drain_to_state(){return 0;}
int v2_viking_keys_on(){return 0;}
int v2_assets_on(){return 0;}
uint32_t v2_assets_read(uint16_t,uint8_t*,uint16_t*,uint8_t*,uint32_t){return 0;}
void v2_midi_shutdown(){}
uint8_t* v2_nopl_regs_data(uint32_t *n){*n=0;return nullptr;}

void v2_nopl_regs_replay(){}
void cabinet_vikings(){
    FILE *f=fopen(RG_CARD_ROMS "/dos/lv_exe.bin","rb");
    auto mem=(uint8_t*)rg_alloc(0x100000,MEM_SLOW);
    memset(mem,0,0x100000);
    if(!f || fread(mem,1,V2_EXE_STATIC_SIZE,f)!=V2_EXE_STATIC_SIZE ||
       rg_storage_stat(RG_CARD_ROMS "/dos/lv_ds.bin").size!=65536){
        rg_gui_alert("Vikings","Check DOS data files");
        rg_system_exit();
    }
    fclose(f);
    lv_route=new uint8_t*[65536]();
    v2_vga=new uint8_t[65536*4]();
    myDrawInfo_v2=(myDrawInfoS_v2*)rg_alloc(sizeof(*myDrawInfo_v2),MEM_SLOW);
    memset(myDrawInfo_v2,0,sizeof(*myDrawInfo_v2));
    frame=rg_surface_create(320,240,RG_PIXEL_565_LE,MEM_SLOW);
    rg_system_set_tick_rate(30);
#ifdef LV_HOST
    if (getenv("LV_MUSIC_ONLY")) v2_options.sfx_volume=0;
#endif
    if (!lv_audio_init()){rg_gui_alert("Vikings","Audio init failed");rg_system_exit();}
    lv_run(mem);
    rg_system_exit();
}
}
void v2_mt32_note_track(uint16_t){}
void v2_mt32_note_stop_all(uint16_t,uint16_t){}
int v2_snes_sfx_vol_hint=-1,v2_snes_sys_id_hint=-1;
bool v2_snes_sound_enabled(){return false;}
void v2_snes_sound_start(){}
int v2_snes_sfx_map(int){return 0;}
void v2_snes_snd_play_sfx(uint8_t,uint8_t){}
void v2_snes_snd_stop_sfx(uint8_t){}
void v2_snes_snd_play_music(uint8_t){}
void v2_snes_snd_level_start(uint16_t){}
void v2_snes_snd_level_exit(uint16_t){}
void v2_snes_snd_menu_open(){}
void v2_snes_snd_menu_close(){}
void v2_snes_snd_set_music_on(bool){}
void v2_snes_snd_set_sfx_on(bool){}
