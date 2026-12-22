#include "compat.h"
#include "SDL2/SDL.h"
struct rg_audio_frame_t{int16_t left,right;};
unsigned long long rg_system_timer();
inline void rg_audio_submit(const rg_audio_frame_t *p,int n){
    static FILE *audio=fopen("test/fm.pcm","wb");
    for(int i=0;i<n;i++)fwrite(&p[i].left,2,1,audio);
}
#define RG_LOGI printf
#ifndef LV_AUDIO_UNIT
enum {RG_KEY_A=1,RG_KEY_B=2,RG_KEY_UP=4,RG_KEY_DOWN=8,RG_KEY_LEFT=16,RG_KEY_RIGHT=32,RG_KEY_MENU=64,RG_KEY_SELECT=128,RG_KEY_START=256,RG_KEY_L=512,RG_KEY_R=1024,RG_PIXEL_565_LE,MEM_SLOW};
struct rg_surface_t{void *data;};
static int flips;
static uint64_t now;
unsigned long long rg_system_timer(){return now+=50;}
uint32_t SDL_GetTicks(){return now/1000;}
void rg_task_delay(unsigned n){now+=n*1000;}
int rg_input_read_gamepad(){if(flips>=300 && flips<306)return RG_KEY_START;
if(flips>=340 && flips<345)return RG_KEY_MENU;
if(flips>=400 && flips<425)return RG_KEY_START;
if(flips>=500 && flips<506)return RG_KEY_B;
if(flips>=320 && flips<530)return 0;
return flips%40<8?RG_KEY_A:flips>200?RG_KEY_RIGHT:0;}
void rg_system_set_tick_rate(int){}
void rg_system_tick(int){}
void rg_system_exit(){exit(2);}
void rg_gui_alert(const char*,const char*){exit(3);}
struct rg_gui_option_t{int arg;const char *label;char *value;int flags;void *cb;};
#define RG_DIALOG_FLAG_NORMAL 1
#define RG_DIALOG_CANCELLED -1
#define RG_DIALOG_END {0,nullptr,nullptr,0,nullptr}
extern bool lv_inventory_open;
static int menus;
int rg_gui_dialog(const char*,const rg_gui_option_t *options,int){
    ++menus;
    return options[2].arg;
}
bool rg_display_sync(bool){return true;}
void rg_display_submit(rg_surface_t *s,int){
 if(++flips%50==0){char name[32];sprintf(name,"test/f%d.raw",flips);FILE*f=fopen(name,"wb");fwrite(s->data,1,153600,f);fclose(f);}
 if(flips==460 && (!lv_inventory_open || menus!=1))exit(4);
 if(flips==600)exit(lv_inventory_open || menus!=1 ? 5 : 0);
}
void *rg_alloc(int n,int){return calloc(1,n);}
rg_surface_t *rg_surface_create(int,int,int,int){return new rg_surface_t{calloc(1,153600)};}
struct stat_t {int size;};
stat_t rg_storage_stat(const char*){return {65536};}
#define RG_LOGI printf
extern "C" void cabinet_vikings();
int main(){cabinet_vikings();}
struct myDrawInfoS_a2_fwd *myDrawInfo;

extern "C" {unsigned char v2_display_palette[1024]; bool v2_display_palette_valid;}



#endif
