#pragma once
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <cstdio>
typedef struct { uint8_t r,g,b,a; } SDL_Color;
struct SDL_Window; struct SDL_PixelFormat; struct SDL_Event;
using SDL_threadID=unsigned;
using SDL_mutex=int;
using Uint32=uint32_t;
using Uint8=uint8_t;
using SDL_Keycode=int;
using SDL_Scancode=int;
#define SDL_CreateMutex() nullptr
#define SDL_LockMutex(x) ((void)0)
#define SDL_UnlockMutex(x) ((void)0)
#define SDL_GetBasePath() nullptr
#define SDL_free free
#define SDL_GetCurrentVideoDriver() "dummy"
#define SDL_ShowSimpleMessageBox(...) ((void)0)
#define SDL_PauseAudio(x) ((void)0)
#define SDL_ThreadID() 0
uint32_t SDL_GetTicks();
uint64_t SDL_GetPerformanceCounter();
inline uint64_t SDL_GetPerformanceFrequency(){return 1000000;}
void SDL_Delay(uint32_t);
struct SDL_Rect {int x,y,w,h;};
