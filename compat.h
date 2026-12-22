#pragma once
#include <stdint.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <process.h>
#include <chrono>
#define __atomic_load_n(p,o) (*(p))
#define __atomic_store_n(p,v,o) (*(p)=(v))
#define __atomic_and_fetch(p,v,o) (*(p)&=(v))
#define __atomic_or_fetch(p,v,o) (*(p)|=(v))
#define __builtin_return_address(n) nullptr
#define __builtin_trap() abort()
#define __attribute__(x)
#define __restrict__ __restrict
#define strcasecmp _stricmp
#define strncasecmp _strnicmp
#define strdup _strdup
#define RG_CARD_ROMS "/card/roms"
inline FILE* pc_open(const char *p,const char *m){return fopen(!strncmp(p,"/card/roms/dos/",15)?p+15:p,m);}
#define fopen pc_open
extern "C" {extern uint16_t g_last_sub12352_new_keydowns;}
