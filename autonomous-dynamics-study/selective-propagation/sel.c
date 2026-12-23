/* C port of the Q216D v3 update (integer Q32), with links between densities. Clock-only signals come from Python tables. */
#include <stdint.h>
#include <math.h>
#include <stddef.h>
typedef __int128 i128; typedef int64_t i64; typedef uint64_t u64;
#define ONE (1LL<<32)
static inline i64 mul(i64 a,i64 b){return (i64)(((i128)a*b+(1LL<<31))>>32);}
static inline i64 divq(i64 a,i64 b){return (i64)((((i128)a<<32)+b/2)/b);} /* a,b>0 */
static u64 mix(u64 z){z=(z^(z>>30))*0xBF58476D1CE4E5B9ULL;z=(z^(z>>27))*0x94D049BB133111EBULL;return z^(z>>31);}
static i64 isq(i128 v){i64 r=(i64)sqrtl((long double)v);while((i128)r*r>v)r--;while((i128)(r+1)*(r+1)<=v)r++;return r;}
typedef struct{u64 s;int matched;u64 seed;} R;
static inline i64 rnd(R*r,int n,int k,int i,int role){
  if(!r->matched){r->s+=0x9E3779B97F4A7C15ULL;return (i64)(mix(r->s)>>32);}
  u64 key=((((u64)n*16+k)*16+i)*4+role)+1; return (i64)(mix(mix(r->seed+0x9E3779B97F4A7C15ULL)+key*0x9E3779B97F4A7C15ULL)>>32);}
/* c[]: THETA,P_FLIP,GAMMA,RESTORE,BETA,CAP,NOISE_K,BOOST_K,REC_K,MIN,SIGMA,TH5,LOW,ADYN,AINFO,AENT,AGEO,.15,4.0,.85,.15 */
/* tab[n][k][r]: signals r=1..9 (R9 without feedback); rot[n][k][2]: Q60 cos,sin given as hi/lo i64 fits i64 */
int run(int sys,int T,const i64*tab,const i64*rot,const i64*c,const int*pairs,int sw,int rest,u64 seed,int matched,
        const int*nb,const int*deg,i64 g,int gate,const int*perm,i64 w1,i64 w0,int k0,int t0,int t1,i64 pulse,
        double drain,const double*lin,int mask,i64 tau,double*wsum,double*S,double*M,int*obsout){
  R r={seed,matched,seed}; i64 st[12][9],sg[12][9],mag[12]; int po[12][9],ob[12]; double fs[12][9];
  for(int k=0;k<12;k++){for(int i=0;i<9;i++){st[k][i]=c[19]+mul(rnd(&r,0,k,i,3),c[20]);po[k][i]=0;sg[k][i]=0;fs[k][i]=st[k][i]/(double)ONE;}ob[k]=2;mag[k]=0;}
  double lx[12]; for(int k=0;k<12;k++)lx[k]=lin?lin[0]:0;
  for(int n=0;n<T;n++){
    i64 B[12]; double Bf[12];
    for(int k=0;k<12;k++){ int d=deg[k]; i128 num=0;
      for(int j=0;j<d;j++){int m=nb[3*k+j];
        if(sys==0){ i64 diff=st[m][4]-st[k][4]; if(gate==1||gate==2){int same=gate==1?ob[perm[m]]==ob[perm[k]]:(diff<tau&&diff>-tau); diff=mul(diff,same?w1:w0); if(n>=400)wsum[same]+=1;} num+=diff; }
        }
      if(sys==0&&gate==3&&d==2){i64 a=st[nb[3*k]][4],b=st[nb[3*k+1]][4],x=st[k][4]; i64 lo=a<b?a:b,hi=a<b?b:a; i64 md=x<lo?lo:(x>hi?hi:x); num=(i128)2*mul(md-x,w1);}
      if(sys==0) B[k]=d?(i64)(((i128)g*num)/(d)):0; /* g integer */
      double s=0; if(sys==1){for(int j=0;j<d;j++){double df=fs[nb[3*k+j]][4]-fs[k][4]; if(gate==2){int same=fabs(df)<tau/(double)ONE; df*=(same?w1:w0)/(double)ONE; if(n>=400)wsum[same]+=1;} s+=df;}
        if(gate==3&&d==2){double a=fs[nb[3*k]][4],b=fs[nb[3*k+1]][4],x=fs[k][4],lo=a<b?a:b,hi=a<b?b:a,md=x<lo?lo:(x>hi?hi:x); s=2*(md-x)*(w1/(double)ONE);}} if(sys==2){for(int j=0;j<d;j++)s+=lx[nb[3*k+j]]-lx[k];}
      Bf[k]=d?g*s/d:0;
      if(((mask>>k)&1)&&n>=t0&&n<t1){B[k]= (sys==0?B[k]:0)+pulse;Bf[k]+=pulse/(double)ONE;}
    }
    for(int k=0;k<12;k++){
      const i64*tb=tab+((size_t)n*12+k)*10;
      if(sys==0){
        i64 app=0,vep=0; for(int i=0;i<9;i++)if(i!=4){i64 e=(st[k][i]-c[0])>>3; if(po[k][i])vep+=e;else app+=e;}
        if(app>c[11]&&vep<c[11])ob[k]=0;else if(vep>c[11]&&app<c[11])ob[k]=1;else if(app<c[12]&&vep<c[12])ob[k]=2;
        sg[k][4]=tb[5];
        for(int i=0;i<9;i++){ if(i==4)continue; int rr=pairs[2*i+po[k][i]]; i64 s=tb[rr];
          if(rr==9){s+=mul(mag[k],c[17]);if(s>c[18])s=c[18];} sg[k][i]=s;
          i64 dr=mul(s<0?-s:s,c[4]);if(dr>c[5])dr=c[5];
          i64 no=mul(mul(rnd(&r,n+1,k,i,0)-(ONE>>1),c[10]),c[6]); i64 x=st[k][i];
          i64 rec=mul(c[2],x-mul(x,x)); x=x-dr+no+mul(B[k],c[7])+mul(rec,c[8]); if(x>ONE)x=ONE;if(x<c[9])x=c[9];
          if(x<c[0]){i64 p=mul(c[1],divq(c[0]-x,c[0])); if(rnd(&r,n+1,k,i,1)<p){if(sw)po[k][i]^=1; if(rest){x+=c[3];if(x>ONE)x=ONE;}}}
          st[k][i]=x; }
        i64 sum=4;for(int i=0;i<9;i++)if(i!=4)sum+=st[k][i]; st[k][4]=sum>>3;
        i64 tot=0; for(int i=0;i<9;i++){int rr=i==4?5:pairs[2*i+po[k][i]]; i64 s=mul(sg[k][i],st[k][i]);
          if(rr==3||rr==4||rr==5||rr==9)tot+=mul(s,c[13]);else if(rr==6)tot+=mul(s,c[14]);else if(rr==7)tot+=mul(s,c[15]);else if(rr==8)tot+=mul(s,c[16]);}
        i64 re=(i64)((((i128)tot*rot[((size_t)n*12+k)*2]+(1<<27))>>28)>>32), im=(i64)((((i128)tot*rot[((size_t)n*12+k)*2+1]+(1<<27))>>28)>>32);
        mag[k]=isq((i128)re*re+(i128)im*im); S[(size_t)n*12+k]=st[k][4]/(double)ONE; M[(size_t)n*12+k]=mag[k]/(double)ONE;
      } else if(sys==1){ double sum=0;
        for(int i=0;i<9;i++){if(i==4)continue; double x=fs[k][i]; double u=rnd(&r,n+1,k,i,0)/(double)ONE-.5;
          x+=-drain+u*.216+.005*Bf[k]+.016*(x-x*x); if(x>1)x=1;if(x<.02)x=.02;
          if(x<.22&&rnd(&r,n+1,k,i,1)/(double)ONE<.07*(.22-x)/.22){x+=.55;if(x>1)x=1;} fs[k][i]=x;sum+=x;}
        fs[k][4]=sum/8; S[(size_t)n*12+k]=fs[k][4]; M[(size_t)n*12+k]=fs[k][4]*(1+tb[2]/(double)ONE);
        if(lin&&lin[0]<0){ /* phase-spread readout: each unit has its own phase of one sine */ double o=0; int j=0;
          for(int i=0;i<9;i++){if(i==4)continue; o+=fs[k][i]*(-lin[0]+(tb[2]*cos(j*M_PI/4)-tb[4]*sin(j*M_PI/4))/(double)ONE); j++;} M[(size_t)n*12+k]=fabs(o)/8; }
      } else { double u=0; for(int i=0;i<4;i++)u+=rnd(&r,n+1,k,i,0)/(double)ONE-.5; /* linear unit: mean, pull, noise */
        lx[k]+=lin[1]*(lin[0]-lx[k])+lin[2]*u+.005*Bf[k]; S[(size_t)n*12+k]=lx[k]; M[(size_t)n*12+k]=lx[k]*(1+tb[2]/(double)ONE);}
      if(obsout)obsout[(size_t)n*12+k]=ob[k];
    }
  } return 0; }
