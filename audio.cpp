// Twin OPL2 output for the DOS SB Pro sequencer. One block per 120 Hz tick.
#define LV_AUDIO_UNIT
#include "rg_system.h"
#include <cstdint>
#include <cstdio>
extern "C" {
#include "fmopl.h"
void v2_ail_tick();
int v2_ail_booted();
void *v2_ail_interp_lock();
void v2_ail_interp_unlock();
}
static FM_OPL *chip[2];
static uint8_t reg[2],timer_ctl,mix_index,mixer[256];
extern "C" void v2_nopl_sbpro_out(uint16_t port,uint8_t val){
    if(port>=0x220 && port<0x224){
        unsigned i=(port-0x220)/2;
        if(!(port&1)){reg[i]=val;return;}
        if(!i && reg[i]==4)timer_ctl=val;
        OPLWrite(chip[i],0,reg[i]);
        OPLWrite(chip[i],1,val);
    }else if(port==0x224)mix_index=val;
    else if(port==0x225)mixer[mix_index]=val;
}
extern "C" uint8_t v2_nopl_sbpro_in(uint16_t port){
    if(port>=0x220 && port<0x224)return (timer_ctl&0x81)==1?0xc0:0;
    return port==0x225?mixer[mix_index]:0xff;
}
static constexpr int rate=22050, max_samples=(rate+119)/120;
static void render_block(){
    static unsigned phase;
    int16_t a[max_samples],b[max_samples];
    phase+=rate;
    int count=phase/120;
    phase%=120;
    v2_ail_interp_lock();
    v2_ail_tick();
    YM3812UpdateOne(chip[0],a,count);
    YM3812UpdateOne(chip[1],b,count);
    v2_ail_interp_unlock();
    rg_audio_frame_t frames[max_samples];
    for(int i=0;i<count;i++){
        // The DOS mixer leaves ample headroom. Combine both FM banks
        // for the cabinet speaker, saturating loud chords instead of wrapping.
        int mix=int(a[i])+int(b[i]);
        int16_t v=mix>32767?32767:mix<-32768?-32768:mix;
        frames[i]={v,v};
    }
    rg_audio_submit(frames,count);
}
#ifdef LV_HOST
extern "C" void v2_nopl_pump(){
    static uint64_t next;
    auto now=rg_system_timer()*120;
    if(!v2_ail_booted()){next=now;return;}
    while(next<=now){render_block();next+=1000000;}
}
#else
extern "C" void v2_nopl_pump(){}
static void mix_task(void*){
    while(!v2_ail_booted())rg_task_delay(10);
    for(;;)render_block();
}
#endif
bool lv_audio_init(){
    for(auto &c:chip){
        c=OPLCreate(3579545,rate);
        if(!c)return false;
    }
#ifndef LV_HOST
    return rg_task_create("lv_audio",mix_task,nullptr,8192,RG_TASK_PRIORITY_4,1)!=nullptr;
#else
    return true;
#endif
}
