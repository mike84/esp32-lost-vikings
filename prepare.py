"""Fetch the locked hardware support and generate an ESP-IDF project."""
import argparse
import json
import runpy
import shutil
import os
from pathlib import Path
import subprocess
import sys

REV = "2a8aa0717eb95d573542c16a35d4150366a2a5af"
if not __debug__:
    raise SystemExit("Run without Python -O to enable the source checks")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--board", required=True, choices=["generic", "freenove"])
parser.add_argument("--pins", type=Path)
args = parser.parse_args()
if args.pins:
    args.pins = args.pins.resolve()
os.chdir(Path(__file__).resolve().parent)
platform = Path(os.environ.get("ARCADE_PLATFORM", ".deps/platform")).resolve()
if "ARCADE_PLATFORM" not in os.environ:
    if not (platform / ".git").is_dir():
        if platform.exists() and any(platform.iterdir()):
            raise SystemExit(f"Expected an empty directory at {platform}")
        subprocess.run(["git", "init", "-q", platform], check=True)
    git = ["git", "-C", platform]
    if subprocess.run(git + ["rev-parse", "--verify", "--quiet", "HEAD"], capture_output=True).returncode:
        subprocess.run(git + ["fetch", "--depth=1", "https://github.com/mike84/esp32-arcade-platform.git", REV], check=True)
        subprocess.run(git + ["checkout", "--detach", REV], check=True)
    if subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() != REV:
        raise SystemExit("Platform revision changed. Move .deps/platform aside and retry.")
sys.path.insert(0, str(platform))
import arcade

sys.path.insert(0, str(Path.cwd()))

if Path("sources.json").exists():
    arcade.LOCK.update(json.loads(Path("sources.json").read_text()))
pins = arcade.board(args)
src = arcade.checkout("quake-src") / "QuakeESP32S3"
duke = arcade.checkout("duke3d-src") / "Duke3D-ESP32S3/main"
app = Path("build/app")
main = app / "main"
write = arcade.write
write(app / "partitions.csv", (platform / "partitions.csv").read_bytes())
write(app / "sdkconfig.defaults", (platform / "desc.defaults").read_bytes())
write(app / "CMakeLists.txt", """cmake_minimum_required(VERSION 3.16)
set(COMPONENTS main)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(lost_vikings)
""")
arcade.quake_display(pins, src / "main", main, "game")
arcade.build_board("game", pins, duke, main)
for name in ['host.c', 'rg_system.h']:
    write(main / name, Path(name).read_bytes())

opl = arcade.checkout('tiny386')
# Rebuild lookup tables in PSRAM. Keep headroom for simultaneous effects.
fm = subprocess.check_output(['git','-C',opl,'show','HEAD:fmopl.c']).decode('latin1')
fm = fm.replace('#define FMOPL_USE_STATIC_TABLE','/* runtime tables */')
fm = fm.replace('Limit( outd[0] ,','Limit( outd[0] / 2,')
write(main/'fmopl.c',fm.encode('latin1'))
write(main/'fmopl.h',(opl/'fmopl.h').read_bytes())
write(main/"SDL2/SDL.h",Path("SDL.h").read_bytes())
engine=arcade.checkout('lv-engine')
runpy.run_path('stage.py',init_globals=dict(main=main,engine=engine))
write(main/'ram.lf',Path('ram.lf').read_bytes())
write(main/'CMakeLists.txt',"""file(GLOB sources *.c *.cpp)
idf_component_register(SRCS ${sources} LDFRAGMENTS ram.lf INCLUDE_DIRS . REQUIRES esp_psram esp_driver_gpio esp_driver_i2c esp_driver_spi esp_driver_i2s esp_driver_sdmmc sdmmc fatfs esp_timer)
target_compile_definitions(${COMPONENT_LIB} PRIVATE BOARD=BOARD_GENERIC)
target_compile_options(${COMPONENT_LIB} PRIVATE -O2 -fno-strict-aliasing -fwrapv -Wno-error -mauto-litpools)
set_source_files_properties(fmopl.c PROPERTIES COMPILE_FLAGS "-O2 -fsingle-precision-constant -DBUILD_ESP32")
target_include_directories(${COMPONENT_LIB} PRIVATE "@ENGINE@")
target_compile_definitions(${COMPONENT_LIB} PRIVATE V2_ONLY BUILD_ESP32)
target_compile_options(${COMPONENT_LIB} PRIVATE -Os -w)
""".replace('@ENGINE@',(engine/'src/sdl').resolve().as_posix()))
print('Prepared', app, args.board)
