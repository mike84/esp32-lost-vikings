"""Run the cabinet engine with fake time, scripted input and a memory display."""
from pathlib import Path
import subprocess, shutil, struct, os, array
root=Path("build/data").resolve()
src=Path(os.environ.get('ARCADE_SOURCES','build')).resolve()/'lv-engine/src/sdl'
test=root/"test"
test.mkdir(exist_ok=True)
for header in src.glob("*.h"):
    shutil.copy(header,test)
# MSVC does not support zero-sized members in the optional state serializer.
p=test/"v2_gamestate.h"
p.write_text(p.read_text(encoding="utf8").replace("name[n];","name[(n)?(n):1];"),encoding="utf8")
here=Path(__file__).resolve().parent
shutil.copy(here/'compat.h',test)
shutil.copy(here/'test_system.h',test/'rg_system.h')
(test/'SDL2').mkdir(exist_ok=True)
shutil.copy(here/'SDL.h',test/'SDL2/SDL.h')
for header in ("unistd.h","strings.h","dirent.h"):
    (test/header).write_text("")
main=here/'build/app/main'
files=['v2_vm.cpp','v2_render_funcs.cpp','v2_gamestate.cpp','v2_hash_hot.cpp','lv_backend.cpp','v2_ail.cpp','v2_ail_native.cpp','lv_audio.cpp']
for name in files+['fmopl.c','fmopl.h']:
    shutil.copyfile(main/name,test/name)
subprocess.run(['cl','/nologo','/c','fmopl.c'],cwd=test,check=True)
subprocess.run(['cl','/nologo','/std:c++17','/MP','/EHsc','/utf-8','/Od','/Gy','/FIcompat.h','/I.','/I'+str(src),'/DLV_HOST','/DV2_ONLY',*files,'fmopl.obj','/Fenative.exe','/link','/OPT:REF'],cwd=test,check=True)
subprocess.run([(test/"native.exe").resolve()],cwd=root,check=True,timeout=30)
def read(i):
    return struct.unpack("<76800H",(test/f"f{i}.raw").read_bytes())
frames=[read(i) for i in (200,300,400,450,550,600)]
assert all(len(set(frame[:320*176]))>=24 and len(set(frame[320*176:]))>=10 for frame in frames)
assert frames[0]!=frames[1] and frames[1]!=frames[2] and frames[-2]!=frames[-1]
def portrait(frame):
    counts=[sum(c>>11>20 and ((c>>5)&63)>20 and (c&31)<12
                for i,c in enumerate(frame[320*176:]) if left<=i%320<left+70)
            for left in (30,118,187)]
    return counts.index(max(counts))
assert portrait(frames[1])!=portrait(frames[2]), "Start did not switch the active Viking"
print("600 flips passed with level graphics, HUD and changing frames")



def pcm():
    samples=array.array('h',(test/'fm.pcm').read_bytes())
    assert len(samples)>15*22050
    assert 1000<max(map(abs,samples))<32767
    return samples
mix=pcm()
subprocess.run([(test/"native.exe").resolve()],cwd=root,check=True,timeout=30,
               env={**os.environ,"LV_MUSIC_ONLY":"1"},stdout=subprocess.DEVNULL)
music=pcm()
assert len(mix)==len(music)
assert sum(abs(x-y)>50 for x,y in zip(mix,music))>2205, "Effects missing"
(test/'music-only.pcm').write_bytes(music.tobytes())
(test/'fm.pcm').write_bytes(mix.tobytes())
print(f"Music and effects differ, {len(mix)/22050:.1f}s peak {max(map(abs,mix))}")
