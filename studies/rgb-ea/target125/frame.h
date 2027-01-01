// SPDX-License-Identifier: GPL-2.0-or-later
// Host experiment only. Final linear values after effects and indicators.
#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct {uint8_t r,g,b;} RGB8;
static inline unsigned sum(RGB8 v){return v.r+v.g+v.b;}
static inline uint8_t scale(uint8_t x,uint32_t num,uint32_t den){
    return x ? 1u+(x-1u)*num/den : 0u;
}
static inline RGB8 scaled(RGB8 p,uint32_t num,uint32_t den){
    return (RGB8){scale(p.r,num,den),scale(p.g,num,den),scale(p.b,num,den)};
}
static inline RGB8 clip125(RGB8 p){
    uint32_t num=1,den=1;
    if(p.r>103){num=102;den=p.r-1u;}
    if(p.g>54 && (p.g-1u)*num>53*den){num=53;den=p.g-1u;}
    if(p.b>75 && (p.b-1u)*num>74*den){num=74;den=p.b-1u;}
    return scaled(p,num,den);
}
static inline unsigned limit125(RGB8 *p,bool left,bool allowed,bool qualified){
    unsigned n=left?20:18, budget=n*(qualified?64:30),total=0,lit=0;
    for(unsigned i=0;i<n;++i){
        RGB8 v=p[i]=allowed?clip125(p[i]):(RGB8){0};
        total+=sum(v);
        lit+=(v.r>0)+(v.g>0)+(v.b>0);
    }
    if(total<=budget)return total;
    unsigned used=0;
    for(unsigned i=0;i<n;++i){
        p[i]=scaled(p[i],budget-lit,total-lit);
        used+=sum(p[i]);
    }
    return used;
}
