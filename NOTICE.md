# Source credits and usage terms

This project integrates existing game code with an ESP32-S3 board adapter. Build tools retrieve the pinned upstream sources locally. Preserve their notices and check the terms of each component before distributing a combined build. No rights to third-party artwork, sound, game data or trademarks are granted here.

- [ESP32 arcade platform](https://github.com/mike84/esp32-arcade-platform/tree/2a8aa0717eb95d573542c16a35d4150366a2a5af) provides the wiring profiles, driver generation and partition layout. Its [source lock](https://github.com/mike84/esp32-arcade-platform/blob/2a8aa0717eb95d573542c16a35d4150366a2a5af/sources.json) identifies recrof’s Quake-ESP32S3 display sources and Duke3D-ESP32S3 codec setup. Neither game’s data is needed.
- [hchunhui/tiny386 at 178c84e1c6](https://github.com/hchunhui/tiny386/tree/178c84e1c67ed672100b27714f2e4e45577e56f7) — Tatsuyuki Satoh’s FM OPL implementation. The build generates its tables at runtime and leaves headroom for effects.
- [akaWolf/LostVikings at 56e950d8c3](https://github.com/akaWolf/LostVikings/tree/56e950d8c3b1cbc1ab57155dd69dbc5e15d620f2) — V2 engine, game scripts interface and its two matching static snapshot files. Keep generated sources and snapshots local. No general redistribution licence is assumed.
