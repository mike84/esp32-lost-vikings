"""Keep the pinned DOS driver's native sequencer, without its desktop interpreter."""
from pathlib import Path
import re

def prepare_sound(src,out):
    def save(name,s):
        path=out/name
        if not path.exists() or path.read_text(encoding='utf8')!=s:
            path.write_text(s,encoding='utf8')
    s=(src/'v2_ail_native.cpp').read_text(encoding='utf8').split('// Self-test vs the interpreter')[0]
    s=s.replace('v2_midi_event(status, d1, d2);','(void)0;')
    save('v2_ail_native.cpp',s)
    s=(src/'v2_ail.cpp').read_text(encoding='utf8')
    def cut(start,end,body=''):
        nonlocal s
        i=s.index(start)
        j=s.index(end,i)
        s=s[:i]+body+'\n'+s[j:]
    cut('static int v2_ailnat_mode(void)', 'static uint16_t v2_ailnat_dispatch',
        'static int v2_ailnat_mode(){return 1;}')
    cut('struct SilentOpl {','static uint16_t rdw(','''
#include <mutex>
static std::recursive_mutex driver;
extern "C" void* v2_ail_interp_lock(){driver.lock();return &driver;}
extern "C" void v2_ail_interp_unlock(){driver.unlock();}
extern "C" uint8_t* v2_ailnat_data();
extern "C" uint16_t v2_ail_interp_drv_para(){return 0xF000;}
extern "C" uint16_t v2_ail_interp_peek(uint16_t off){
    const auto p=v2_ailnat_data();
    return p[off]|(p[uint16_t(off+1)]<<8);
}
static uint16_t sh_call(uint16_t fn,const uint16_t* args,int n){
    std::lock_guard<std::recursive_mutex> guard(driver);
    return v2_ailnat_dispatch(fn,args,n);
}
''')
    cut('    v2_ail_interp_use(0);', '    if (v2_ailnat_mode()) {')
    cut('    if (getenv("V2_AILNAT_SELFTEST"))', '    return 1;\n}')
    s=s[:s.index("static bool g_orig_inited")]
    s=s.replace('static bool     g_booted = false;', 'static std::atomic<bool> g_booted{false};')
    s=s.replace('v2_ailnat_mode() ? v2_ailnat_last_dx()\n                                       : v2_ail_interp_last_dx()', 'v2_ailnat_last_dx()')
    s=s.replace('v2_nopl_set_tick_hz(g_tick_hz);','(void)0;')
    start='        sh_call(0xAA, a, 2);'
    assert s.count(start)==1
    s=s.replace(start,'''        std::lock_guard<std::recursive_mutex> guard(driver);
        sh_call(0xAA, a, 2);
        // Track 0 is the intro. Leave it and all effect slots at DOS tempo.
        if(si==0 && handle!=0xffff && v2gs(s).music_track()!=0){
            constexpr uint16_t music_percent=50;
            uint16_t tempo[]={drv,handle,music_percent,0};
            sh_call(0xB2,tempo,4);
        }''')
    s='#define lv_trace(...) (0)\n'+s.replace('fprintf(', 'lv_trace(')
    s+='''
extern "C" void v2_ail_tick(){
    if(g_booted){uint16_t a[]={0};sh_call(0x67,a,1);}
}
extern "C" int v2_ail_booted(){return g_booted?1:0;}
extern "C" void v2_ail_parity_verify(int){}
'''
    save('v2_ail.cpp',s)
    save('lv_audio.cpp',Path(__file__).with_name("audio.cpp").read_text())
