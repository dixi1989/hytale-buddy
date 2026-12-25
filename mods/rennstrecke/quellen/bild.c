/* Zeichnet die Welt aus welt.py als Bild (PPM). Farben kommen aus farben.txt: name r g b art
   Aufruf: bild DATEN farben.txt AUS.ppm BREITE HOEHE  kx ky kz  zx zy zz  bildwinkel  [schnitt_y]
   Bauen:  gcc -O3 -march=native -fopenmp bild.c -lm -o bild */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define N 512
#define H 224
#define O 256
typedef struct{float x,y,z;}V;
static unsigned short*B;static unsigned char*W,*Ro;static unsigned*T;static float C[256][3];static int art[256];static int nn;
static V v(float x,float y,float z){V a={x,y,z};return a;}
static V nrm(V a){float l=sqrtf(a.x*a.x+a.y*a.y+a.z*a.z);return v(a.x/l,a.y/l,a.z/l);}
static int in(int x,int y,int z){return x>=0&&x<N&&z>=0&&z<N&&y>=0&&y<H;}
#define I(x,y,z) ((size_t)(y)*N*N+(size_t)(z)*N+(x))
static int solid(int x,int y,int z){if(!in(x,y,z))return 0;return B[I(x,y,z)];}
static int cut=H;
static unsigned hh(int x,int y,int z){unsigned h=x*374761393u+y*668265263u+z*2147483647u;h=(h^(h>>13))*1274126177u;return h^(h>>16);}
/* art: 0 Wuerfel 1 Glas 2 Pflanze (klein) 3 halbe Stufe 4 Treppe 5 Zaun 6 leuchtet 7 Ziel 8 Blaetter */
static int treff(int b,int x,int y,int z,V o,V d,float t0,float t1,float*th,V*n){ /* Teilformen: kleine Kaesten im Block */
  float k[3][6];int c=0;int a=art[b];
  if(a==3){float q[6]={0,0,0,1,.5,1};memcpy(k[c++],q,24);}
  else if(a==4){float q[6]={0,0,0,1,.5,1};memcpy(k[c++],q,24);int r=Ro[I(x,y,z)]&3;float s[4][6]={{0,.5,0,1,1,.5},{0,.5,0,.5,1,1},{0,.5,.5,1,1,1},{.5,.5,0,1,1,1}};memcpy(k[c++],s[r],24);}
  else if(a==5){float q[6]={.38,0,.38,.62,1,.62};memcpy(k[c++],q,24);int e=(solid(x+1,y,z)==b)||(solid(x-1,y,z)==b);int f=(solid(x,y,z+1)==b)||(solid(x,y,z-1)==b);
    if(e){float s[6]={0,.55,.45,1,.8,.55};memcpy(k[c++],s,24);} if(f){float s[6]={.45,.55,0,.55,.8,1};memcpy(k[c++],s,24);}}
  else if(a==2){float q[6]={.3,0,.3,.7,.6,.7};memcpy(k[c++],q,24);}
  int hit=0;*th=1e9;
  for(int i=0;i<c;i++){float lo=t0-1e-4,hi=t1+1e-4;V m=v(0,0,0);float oo[3]={o.x-x,o.y-y,o.z-z},dd[3]={d.x,d.y,d.z};int ax=-1;
    for(int j=0;j<3;j++){float A=(k[i][j]-oo[j])/dd[j],E=(k[i][j+3]-oo[j])/dd[j];if(A>E){float q=A;A=E;E=q;}if(A>lo){lo=A;ax=j;}if(E<hi)hi=E;}
    if(lo<hi&&lo<*th){*th=lo;hit=1;if(ax==0)m.x=dd[0]>0?-1:1;if(ax==1)m.y=dd[1]>0?-1:1;if(ax==2)m.z=dd[2]>0?-1:1;if(ax>=0)*n=m;}}
  return hit;}
static V himmel(V d){float t=fmaxf(d.y,0);t=powf(t,.55);return v(.80-.52*t,.90-.36*t,1.0-.10*t);}
/* liefert Farbe des ersten Treffers; schatten!=0: nur ob etwas im Weg ist */
static int strahl(V o,V d,float max,int schatten,V*aus,float*dist,int tiefe);
static int strahl(V o,V d,float max,int schatten,V*aus,float*dist,int tiefe){
  if(fabsf(d.x)<1e-6)d.x=1e-6;if(fabsf(d.y)<1e-6)d.y=1e-6;if(fabsf(d.z)<1e-6)d.z=1e-6;
  float t=0;{ /* bis zur Kiste vorspringen */ float lo=0,hi=max;float oo[3]={o.x,o.y,o.z},dd[3]={d.x,d.y,d.z},g[3]={N,H,N};for(int j=0;j<3;j++){float A=-oo[j]/dd[j],E=(g[j]-oo[j])/dd[j];if(A>E){float q=A;A=E;E=q;}if(A>lo)lo=A;if(E<hi)hi=E;}if(lo>=hi)goto himmel;t=lo+1e-3;}
  {int x=floorf(o.x+d.x*t),y=floorf(o.y+d.y*t),z=floorf(o.z+d.z*t);int sx=d.x>0?1:-1,sy=d.y>0?1:-1,sz=d.z>0?1:-1;
  float tx=((x+(sx>0))-o.x)/d.x,ty=((y+(sy>0))-o.y)/d.y,tz=((z+(sz>0))-o.z)/d.z,dx=fabsf(1/d.x),dy=fabsf(1/d.y),dz=fabsf(1/d.z);V n=v(0,1,0);
  float glas=0;int wv=0;float wt=0;V wn=v(0,1,0);
  while(in(x,y,z)&&t<max){int b=y<cut?B[I(x,y,z)]:0;float te=fminf(tx,fminf(ty,tz));
    if(!schatten&&!wv&&W[I(x,y,z)]&&y<cut){wv=W[I(x,y,z)];wt=t;wn=n;}
    if(b){int a=art[b];float tr=t;V nn_=n;int ok=1;
      if(a==1){if(!schatten){float u,w;float px=o.x+d.x*t-x,py=o.y+d.y*t-y,pz=o.z+d.z*t-z;if(n.x!=0){u=pz;w=py;}else if(n.z!=0){u=px;w=py;}else{u=px;w=pz;}
            if(u<.04||u>.96||w<.04||w>.96)ok=1;else{ok=0;glas+=.07;}}else ok=0;}
      else if(a==2||a==3||a==4||a==5)ok=(a==2&&schatten)?0:treff(b,x,y,z,o,d,t,te,&tr,&nn_);
      if(ok){ if(schatten)return 1;
        float r=C[b][0],g=C[b][1],bl=C[b][2];V p=v(o.x+d.x*tr,o.y+d.y*tr,o.z+d.z*tr);
        if(!strcmp("",""))
        if(a==9){unsigned c=T[(size_t)z*N+x];if(nn_.y>.5||fabsf(p.y-y-1)<.2){r=((c>>16)&255);g=(c>>8)&255;bl=c&255;}}
        if(a==7){int u=floorf((p.x)*2+.001),w=floorf(p.z*2+.001),q=floorf(p.y*2+.001);int s=(nn_.y!=0)?u+w:(nn_.x!=0?w+q:u+q);r=g=bl=(s&1)?235:28;}
        float j=.93+.14*((hh(x,y,z)&255)/255.f);int px=floorf(p.x*8+.001),py=floorf(p.y*8+.001),pz=floorf(p.z*8+.001);j*=.96+.08*((hh(px,py,pz)&255)/255.f);if(a==6||a==7)j=1;
        V s=nrm(v(.45,.72,.42));/* Sonne von Suedosten */ float li=fmaxf(0,nn_.x*s.x+nn_.y*s.y+nn_.z*s.z);
        V q=v(p.x+nn_.x*.01,p.y+nn_.y*.01,p.z+nn_.z*.01);if(li>0&&cut>=H&&strahl(q,s,260,1,0,0,0))li=0;
        /* weiche Ecken */ float ao=0;int cx=floorf(q.x),cy=floorf(q.y),cz=floorf(q.z);for(int e=0;e<6;e++){static int E[6][3]={{1,0,0},{-1,0,0},{0,0,1},{0,0,-1},{0,1,0},{0,2,0}};int bb=solid(cx+E[e][0],cy+E[e][1],cz+E[e][2]);if(bb&&art[bb]!=1&&art[bb]!=2)ao+=.07;}
        float hell=(.50+.10*nn_.y)*(1-ao)+.72*li;if(a==6)hell=1.25;
        V f=v(r*j*hell/255,g*j*hell*.99/255,bl*j*(hell+.05*(li==0))/255);
        if(wv){float ti=fminf(1,(tr-wt)*.16+.42);if(wv==2){ti=.80;float st=.75+.25*((hh(floorf((o.x+d.x*wt)*4),0,floorf((o.z+d.z*wt)*4))&255)/255.f)*((hh(floorf((o.x+d.x*wt)*3),floorf((o.y+d.y*wt)*1.0),3)&3)?1:1.25f);f=v(f.x*.2+.74*st,f.y*.2+.88*st,f.z*.2+.98*st);}
          else{f=v(f.x*(1-ti)+.10*ti,f.y*(1-ti)+.48*ti,f.z*(1-ti)+.72*ti);
            if(tiefe<1&&wn.y>.5){V hp=v(o.x+d.x*wt,o.y+d.y*wt+.02,o.z+d.z*wt);V rd=v(d.x,-d.y,d.z);rd.x+=.02*sinf(hp.x*2.1+hp.z);rd.z+=.02*sinf(hp.z*2.7);V rf;strahl(hp,rd,300,0,&rf,0,tiefe+1);float fr=.10+.6*powf(1-fabsf(d.y),3);f=v(f.x*(1-fr)+rf.x*fr,f.y*(1-fr)+rf.y*fr,f.z*(1-fr)+rf.z*fr);}}}
        float ne=1-expf(-tr/900);V hi=himmel(v(d.x,.05,d.z));f=v(f.x*(1-ne)+hi.x*ne,f.y*(1-ne)+hi.y*ne,f.z*(1-ne)+hi.z*ne);
        glas=fminf(glas,.4);f=v(f.x*(1-glas)+.72*glas,f.y*(1-glas)+.88*glas,f.z*(1-glas)+.95*glas);*aus=f;if(dist)*dist=tr;return 1;}}
    if(tx<=ty&&tx<=tz){x+=sx;t=tx;tx+=dx;n=v(-sx,0,0);}else if(ty<=tz){y+=sy;t=ty;ty+=dy;n=v(0,-sy,0);}else{z+=sz;t=tz;tz+=dz;n=v(0,0,-sz);}}}
  himmel:if(schatten)return 0;
  if(d.y<0){float tb=(81-o.y)/d.y;if(tb>0){float ne=1-expf(-tb/900);V hi=himmel(v(d.x,.05,d.z));*aus=v(.36*(1-ne)+hi.x*ne,.60*(1-ne)+hi.y*ne,.17*(1-ne)+hi.z*ne);return 0;}}
  *aus=himmel(nrm(d));return 0;}
static void*lies(const char*d,const char*f,size_t n){char p[999];snprintf(p,999,"%s/%s",d,f);FILE*q=fopen(p,"rb");void*m=malloc(n);if(!q||fread(m,1,n,q)!=n){fprintf(stderr,"%s fehlt\n",p);exit(1);}fclose(q);return m;}
int main(int c,char**a){size_t n=(size_t)N*N*H;B=lies(a[1],"blocks.bin",n*2);W=lies(a[1],"fluid.bin",n);Ro=lies(a[1],"rot.bin",n);T=lies(a[1],"tint.bin",N*N*4);
  char p[999],nm[99],l[256][99];snprintf(p,999,"%s/namen.txt",a[1]);FILE*f=fopen(p,"r");while(fscanf(f,"%98s",l[nn])==1)nn++;fclose(f);
  for(int i=0;i<nn;i++){C[i][0]=255;C[i][1]=0;C[i][2]=255;art[i]=-1;}f=fopen(a[2],"r");float r,g,b;int k;while(fscanf(f,"%98s %f %f %f %d",nm,&r,&g,&b,&k)==5)for(int i=0;i<nn;i++)if(!strcmp(l[i],nm)){C[i][0]=r;C[i][1]=g;C[i][2]=b;art[i]=k;}
  fclose(f);for(int i=1;i<nn;i++)if(art[i]<0){printf("ohne Farbe: %s\n",l[i]);art[i]=0;}
  int w=atoi(a[4]),h=atoi(a[5]);V o=v(atof(a[6])+O,atof(a[7]),atof(a[8])+O),z=v(atof(a[9])+O,atof(a[10]),atof(a[11])+O);float fo=tanf(atof(a[12])*M_PI/360);if(c>13)cut=atoi(a[13]);
  V d=nrm(v(z.x-o.x,z.y-o.y,z.z-o.z)),re=nrm(v(-d.z,0,d.x));if(fabsf(d.y)>.999)re=v(1,0,0);V up=v(re.y*d.z-re.z*d.y,re.z*d.x-re.x*d.z,re.x*d.y-re.y*d.x);
  unsigned char*m=malloc(w*h*3);
#pragma omp parallel for schedule(dynamic,8)
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){V s=v(0,0,0);for(int q=0;q<4;q++){float u=((x+(q&1)*.5+.25)/w*2-1)*fo,t=(1-(y+(q>>1)*.5+.25)/h*2)*fo*h/w;V e=nrm(v(d.x+re.x*u+up.x*t,d.y+re.y*u+up.y*t,d.z+re.z*u+up.z*t)),fa;strahl(o,e,2000,0,&fa,0,0);s.x+=fa.x/4;s.y+=fa.y/4;s.z+=fa.z/4;}
    float ff[3]={s.x,s.y,s.z};for(int q=0;q<3;q++){float t=ff[q];t=t<0?0:t;t=t>1?1:t;m[(y*w+x)*3+q]=powf(t,.92)*255;}}
  f=fopen(a[3],"wb");fprintf(f,"P6 %d %d 255\n",w,h);fwrite(m,1,w*h*3,f);fclose(f);}
