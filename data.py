"""Validate your DOS data and stage the three files under build/data."""
import os, shutil, sys, zlib, zipfile
from pathlib import Path
out=Path('build/data')
engine=Path(os.environ.get('ARCADE_SOURCES','build'))/'lv-engine'
source=Path(sys.argv[1])
if zipfile.is_zipfile(source):
    with zipfile.ZipFile(source) as z:
        member,=[e for e in z.infolist() if Path(e.filename).name.upper()=='DATA.DAT' and e.file_size==1570444]
        data=z.read(member)
else:
    data=source.read_bytes()
if len(data)!=1570444 or zlib.crc32(data)!=0xe81666dd:
    raise SystemExit('Expected DOS DATA.DAT with CRC32 E81666DD')
out.mkdir(parents=True,exist_ok=True)
for name in ('ds','exe'):
    shutil.copyfile(engine/(name+'_static.bin'),out/('lv_'+name+'.bin'))
(out/'The Lost Vikings (Native).img').write_bytes(data)
print("Copy the three files in build/data into /roms/dos/")
