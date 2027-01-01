// SPDX-License-Identifier: GPL-2.0-or-later
#include "frame.h"
#include <assert.h>
#include <stdio.h>
static uint32_t state=1234;
static uint8_t rnd(void){state=1664525u*state+1013904223u; return state>>24;}
int main(void){
    for(unsigned k=0;k<4;++k){
        bool left=k&1,q=k&2;
        unsigned n=left?20:18,b=q?64:30;
        RGB8 frame[20],orig[20];
        for(unsigned t=0;t<25000;++t){
            bool allow=t%13!=0;
            for(unsigned i=0;i<n;i++){
                RGB8 v={rnd(),rnd(),rnd()};
                if(i==0)v=(RGB8){1,0,0};
                if(i==1)v=(RGB8){0};
                orig[i]=frame[i]=v;
            }
            unsigned used=limit125(frame,left,allow,q),actual=0;
            for(unsigned i=0;i<n;i++){
                RGB8 v=frame[i],u=orig[i];
                assert(v.r<=103&&v.g<=54&&v.b<=75);
                assert(v.r<=u.r&&v.g<=u.g&&v.b<=u.b);
                assert((v.r>0)==(allow&&u.r)&&(v.g>0)==(allow&&u.g)&&(v.b>0)==(allow&&u.b));
                actual+=sum(v);
            }
            assert(actual==used&&used<=b*n);
        }
        const RGB8 in[]={{255,0,0},{0,255,0},{0,0,255},{255,255,0},{255,255,255}};
        const unsigned want[]={b,q?54:30,b,b,3*(b/3)};
        for(unsigned c=0;c<5;c++){
            for(unsigned i=0;i<n;++i)frame[i]=in[c];
            assert(limit125(frame,left,true,q)==want[c]*n);
            for(unsigned i=0;i<n;++i)assert(sum(frame[i])==want[c]);
        }
        const RGB8 flash[]={{103,0,0},{54,54,54},{0,54,0},{0,0,75}};
        const unsigned counts[]={4,3,9,6};
        for(unsigned c=0;c<4;c++){
            for(unsigned i=0;i<n;i++)orig[i]=frame[i]=i<counts[c]?flash[c]:(RGB8){1,1,1};
            limit125(frame,left,true,q);
            for(unsigned i=0;i<n;i++)assert(sum(frame[i])==sum(orig[i]));
        }
        unsigned keys=b*n/103;
        for(unsigned i=0;i<n;i++)frame[i]=(RGB8){i<keys?255:0,0,0};
        assert(limit125(frame,left,true,q)==keys*103);
    }
    puts("100000 randomized frames and uniform / accent cases passed");
}
