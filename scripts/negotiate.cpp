// Small two-layer grid router for Dialume. Grid step 0.20 mm (0.10 mm for SENSOR input scaled by two).
// Rectangular pad envelopes are deliberately conservative.
#include <algorithm>
#include <random>
#include <sstream>
#include <cmath>
#include <iostream>
#include <queue>
#include <vector>
using namespace std;
#ifdef SENSOR
constexpr int W=161,H=266;
#else
constexpr int W=621,H=421;
#endif
constexpr int N=W*H;
struct P{int id,x,y,z; double w,h;};
int escapeZone[2*N];
int block[2*N],via[N],parentN[2*N],distN[2*N],seen[2*N],stamp;
vector<vector<int>> pads;
int at(int x,int y,int z){return z*N+y*W+x;}
int X(int p){return p%W;}
int Y(int p){return p%N/W;}
void mark(int &p,int id){p=(!p||p==id)?id:-1;}
void reserve_area(int pos,double w,double h,int id,bool through,bool pad,bool fine=false){
    int x=X(pos),y=Y(pos);
    for(int i=max(0,x-int(w+8));i<=min(W-1,x+int(w+8));++i)
    for(int j=max(0,y-int(h+8));j<=min(H-1,y+int(h+8));++j){
        double d=hypot(max(0.,abs(i-x)-w),max(0.,abs(j-y)-h));
#ifdef SENSOR
        if(d<(pad?2.54:2.28)){
#else
        if(d< (fine?1.78:pad?2.16:1.60)) {
#endif
            mark(block[at(i,j,pos/N)],id);
            if(through) mark(block[at(i,j,1-pos/N)],id);
        }
#ifdef SENSOR
        if(d<(pad?4.73:4.18))
#else
        if(d<(pad?3.40:2.91))
#endif
            mark(via[at(i,j,0)],pad?-1:id);
    }
}
extern vector<bool> plated;
int main(int argc,char **argv){
    int n; cin>>n; pads.resize(n+1);
    int id,z;double x,y,w,h;
    while(cin>>id>>x>>y>>w>>h>>z){
        if(z==3)continue;
#ifdef SENSOR
        if (z==2 && w==2.2 && h==2.2){
            int a=at(round(x*5),round(y*5),0);
            plated[a]=true;
            if(id>0)pads[id].push_back(a);
            for(int i=0;i<W;i++)for(int j=0;j<H;j++){
                double d=hypot(i-x*5,j-y*5);
                if(d<7.85){mark(block[at(i,j,0)],id);mark(block[at(i,j,1)],id);}
                if(d<9.6)via[at(i,j,0)]=-1;
            }
            continue;
        }
#endif
#ifndef SENSOR
        if(z==2 && ((w==h && w<=4.1 && w>=1.6) || (id<0 && (w==5 || (w==2.32 && h==1.90))))) {
            int p=at(round(x*5),round(y*5),0);
            plated[p]=true;
            if(id>0)pads[id].push_back(p);
            if(id>0 && w==1.65 && y<36)
            for(int k=-21;k<=21;k++)for(int j=-3;j<=3;j++)escapeZone[p+k+j*W]=escapeZone[p+k+j*W+N]=id;
            for (int i=max(0,X(p)-16);i<=min(W-1,X(p)+16);++i)
            for (int j=max(0,Y(p)-16);j<=min(H-1,Y(p)+16);++j){
                double d=hypot(max(0.,abs(.2*i-x)-(w-h)*.5),.2*j-y)-h*.5;
                if(d<(id<0?.424:.37)){mark(block[at(i,j,0)],id);mark(block[at(i,j,1)],id);}
                if(d<.60) mark(via[at(i,j,0)],-1);
            }
            continue;
        }
#endif
        if(z==6){
            // Fixed back-side converter copper. No additional tree targets.
            reserve_area(at(round(x*5),round(y*5),1),2.5*w,2.5*h,id,false,true);
            continue;
        }
        if(z==5){
            // Circular hardware exclusion, margin for copper width and grid diagonals.
            for(int k=0;k<N;k++){
                double d=hypot(.2*X(k)-x,.2*Y(k)-y)-w;
                if(d<.23)block[k]=block[k+N]=-1;
                if(d<.41)via[k]=-1;
            }
            continue;
        }
        if(z==4){
            for(int k=0;k<N;k++){
                double d=hypot(.2*X(k)-x,min(.2*Y(k)-y,0.))-w;
                if(d<.80)block[k]=block[k+N]=-1;
                if(d<1.05)via[k]=-1;
            }
            continue;
        }
        int p=at(round(x*5),round(y*5),z==2?0:z);
        if(z==2)plated[p]=true;
        if(id>0)pads[id].push_back(p);
        if(id>0 && y<36 && (abs(x-40.13)<.01||abs(x-55.37)<.01||abs(x-47.255)<.01||abs(x-62.495)<.01)){
            for(int k=-21;k<=21;k++)for(int j=-3;j<=3;j++)
                escapeZone[p+k+j*W]=escapeZone[p+k+j*W+N]=id;
        }
#ifndef SENSOR
        // Leave a straight exit on both sides of fine-pitch TSSOP lands.
        if(z==1 && h==.4 && w==1.5){
            for(int k=-9;k<=9;k++)escapeZone[p+k]=id;
        }
        if(z==1 && w==.2){
            for(int k=0;k<=9;k++)escapeZone[p+k*W]=id;
        }
#else
        if(z==0 && w==.6){
            for(int k=-12;k<=18;k++)escapeZone[p+k*W]=id;
        }
#endif
        reserve_area(p,2.5*w,2.5*h,id,z==2,true,z!=2&&(h<=.41||w<=.41));
    }
    for(int i=0;i<N;i++)if(X(i)<5||X(i)>=W-5||Y(i)<5||Y(i)>=H-5)block[i]=block[i+N]=via[i]=-1;
#ifdef SENSOR
    for(int k=0;k<N;k++){
        double d=hypot(max(0,abs(X(k)-80)-43),max(0,Y(k)-171));
        if((Y(k)>235&&X(k)>109)||d<4.2)block[k]=block[k+N]=-1;
        if(d<6.1||X(k)<7||X(k)>153||Y(k)<7||Y(k)>258|| (Y(k)>232&&X(k)>107))via[k]=-1;
    }
#endif

    vector<vector<int>> use(n+1),keep(n+1);
    vector<string> lines(n+1);
    vector<int> nets;
    for(int i=1;i<=n;i++)nets.push_back(i);
    mt19937 rng(argc>1?atoi(argv[1]):93);
    static int pressure[3*N],history[3*N],visited[2*N],localVia[N];
    for(int iter=0;iter<800;iter++){
    shuffle(nets.begin(),nets.end(),rng);
    int pen=min(2500,28+10*iter);
    for(int net:nets){
        for(int k:keep[net])--pressure[k];
        keep[net].clear();use[net].clear();
        ostringstream out;
        auto claim=[&](int p){
            use[net].push_back(p);
            int x=X(p),y=Y(p);
            bool hole=p>=2*N;
            #ifdef SENSOR
            for(int i=-6;i<=6;i++)for(int j=-6;j<=6;j++){
                int d=i*i+j*j,b=p%N+i+j*W;
                if(!hole && d<9)keep[net].push_back(p+i+j*W);
                if(hole && d<=22){keep[net].push_back(b);keep[net].push_back(b+N);}
                if(d<=(hole?42:22))keep[net].push_back(b+2*N);
                if(hole && d<=42)localVia[b]=net+iter*1000;
            }
#else
            for(int i=-3;i<=3;i++)for(int j=-3;j<=3;j++){
                int d=i*i+j*j,b=p%N+i+j*W;
                if(!hole && d<=2)keep[net].push_back(p+i+j*W);
                if(hole && d<=8){keep[net].push_back(b);keep[net].push_back(b+N);}
                if(d<=(hole?15:8))keep[net].push_back(b+2*N);
                if(hole && d<=15)localVia[b]=net+iter*1000;
            }
#endif
        };
        auto rest=pads[net]; if(rest.size()<2)continue;
        vector<int> tree{rest[0]}; rest.erase(rest.begin());
        while(!rest.empty()){
            int best=9999,t=0;
            for(int a:tree)for(int b:rest){
                int m=abs(X(a)-X(b))+abs(Y(a)-Y(b));
                if(m<best){t=b;best=m;}
            }
            ++stamp;
            using Node=pair<int,int>;
            priority_queue<Node,vector<Node>,greater<Node>> q;
            auto push=[&](int p,int g,int prev){
                if(seen[p]==stamp && distN[p]<=g)return;
                int dx=abs(X(p)-X(t)),dy=abs(Y(p)-Y(t));
                seen[p]=stamp; distN[p]=g;parentN[p]=prev;
                q.emplace(g+10*max(dx,dy)+4*min(dx,dy),p);
            };
            for(int a:tree){
                push(a,0,-1);
            }
            // Through pads are identified by the input, not by overlapping tracks.

            for(int a:tree)if(plated[a%N])push(a%N+N,0,-1);
            int goal=-1;
            while(!q.empty()){
                int p=q.top().second;q.pop(); if(visited[p]==stamp)continue;visited[p]=stamp;
                if(p==t||(plated[t%N]&&p%N==t%N)){goal=p;break;}
                for(int d:{1,-1,W,-W,W+1,W-1,-W+1,-W-1}){
                    int b=p+d;if(block[b]&&block[b]!=net)continue;
                    bool diag=abs(d)!=1&&abs(d)!=W;
                    push(b,distN[p]+history[b]+pen*pressure[b]+(escapeZone[b]&&escapeZone[b]!=net?75:0)+(diag?14:10)*(net==(n==100?32:10)?3:1)+(parentN[p]>=0&&p-parentN[p]!=d?8:0),p);
                }
                if(!via[p%N]&&localVia[p%N]!=net+iter*1000){
                    int b=p<N?p+N:p-N;
                    if(!block[b]||block[b]==net) push(b,distN[p]+146+history[b]+history[2*N+p%N]+pen*(pressure[b]+pressure[2*N+p%N]),p);
                }
            }
            if(goal<0){cerr<<"unrouted "<<net<<" target "<<X(t)*.2<<" "<<Y(t)*.2<<"\n";return 2;}
            int end=goal;
            for(int p=goal;p!=-1;p=parentN[p]){
                int b=parentN[p];bool hole=b>=0&&abs(b-p)==N;
                if(b>=0) tree.push_back(p);
                claim(p);
                if(hole){
                    claim(2*N+p%N);
                    out<<net<<" 2 "<<X(p)<<" "<<Y(p)<<" 0 0\n";
                    end=b;
                }else if(b>=0&&(parentN[b]==-1||p-b!=b-parentN[b])){
                    out<<net<<" "<<p/N<<" "<<X(end)<<" "<<Y(end)<<" "<<X(b)<<" "<<Y(b)<<"\n";end=b;
                }
            }
            tree.push_back(t);rest.erase(find(rest.begin(),rest.end(),t));
        }

        auto &a=keep[net];sort(a.begin(),a.end());a.erase(unique(a.begin(),a.end()),a.end());
        for(int k:a)++pressure[k];
        lines[net]=out.str();
    }
    vector<int> conflict;
    int bad=0;
    for(int net=1;net<=n;net++){
        bool hit=false;
        for(int k:keep[net])--pressure[k];
        for(int p:use[net])if(pressure[p]){
            history[p]+=min(250,15+2*iter);hit=true;bad++;
            if(iter>20 && iter%10==0)cerr<<"collision "<<net<<" "<<X(p)*.2<<" "<<Y(p)*.2<<" "<<p/N<<endl;
        }
        for(int k:keep[net])++pressure[k];
        if(hit)conflict.push_back(net);
    }
    cerr<<iter<<" "<<conflict.size()<<" "<<bad<<endl;
    if(!bad || iter==799){
        for(auto &s:lines)cout<<s;
        return bad?1:0;
    }
    if(iter%45!=44)nets=conflict;
    else {nets.clear();for(int net=1;net<=n;net++)nets.push_back(net);}
    }
}
vector<bool> plated(N);
