// Denoisers for stored frame sequences, exported for Python (ctypes): OptiX 8.0 temporal model and a port of Falcor's SVGFPass.
// The SVGF part is derived from Falcor and is subject to the following licence.
/***************************************************************************
 # Copyright (c) 2015-23, NVIDIA CORPORATION. All rights reserved.
 #
 # Redistribution and use in source and binary forms, with or without
 # modification, are permitted provided that the following conditions
 # are met:
 #  * Redistributions of source code must retain the above copyright
 #    notice, this list of conditions and the following disclaimer.
 #  * Redistributions in binary form must reproduce the above copyright
 #    notice, this list of conditions and the following disclaimer in the
 #    documentation and/or other materials provided with the distribution.
 #  * Neither the name of NVIDIA CORPORATION nor the names of its
 #    contributors may be used to endorse or promote products derived
 #    from this software without specific prior written permission.
 #
 # THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS "AS IS" AND ANY
 # EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 # IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR
 # PURPOSE ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT OWNER OR
 # CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
 # EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
 # PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR
 # PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY
 # OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
 # (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
 # OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
 **************************************************************************/
#include <cuda_runtime.h>
#include <cuda.h>
#include <optix.h>
#include <optix_function_table_definition.h>
#include <optix_stubs.h>
#include <cstdio>
#include <algorithm>
#define API extern "C" __declspec(dllexport)
#define CK(x) do{ int e_=(int)(x); if(e_){ fprintf(stderr,"%s:%d %s -> %d\n",__FILE__,__LINE__,#x,e_); return e_; } }while(0)
static int W,H; static size_t N;
// ---------------- OptiX
static OptixDeviceContext ctx; static OptixDenoiser dn; static OptixDenoiserGuideLayer gl; static OptixDenoiserLayer ly; static CUdeviceptr st,sc,hi; static size_t stN,scN; static float4 *oC,*oA,*oN,*oO,*oP; static float2* oF; static void *g0,*g1; static size_t gN;
static OptixImage2D im(void*p,int s,OptixPixelFormat f){ OptixImage2D o; o.data=(CUdeviceptr)p; o.width=W; o.height=H; o.rowStrideInBytes=W*s; o.pixelStrideInBytes=s; o.format=f; return o; }
API int ox_init(int w,int h){
    W=w;H=h;N=(size_t)w*h; CK(cudaFree(0)); CK(optixInit()); OptixDeviceContextOptions o={}; CK(optixDeviceContextCreate(0,&o,&ctx));
    OptixDenoiserOptions d={}; d.guideAlbedo=1; d.guideNormal=1; CK(optixDenoiserCreate(ctx,OPTIX_DENOISER_MODEL_KIND_TEMPORAL,&d,&dn));
    OptixDenoiserSizes z={}; CK(optixDenoiserComputeMemoryResources(dn,W,H,&z)); stN=z.stateSizeInBytes; scN=z.withoutOverlapScratchSizeInBytes;
    fprintf(stderr,"optix state %zu scratch %zu bytes\n",stN,scN); CK(cudaMalloc((void**)&st,stN)); CK(cudaMalloc((void**)&sc,scN)); CK(cudaMalloc((void**)&hi,4));
    for(float4**p:{&oC,&oA,&oN,&oO,&oP}) CK(cudaMalloc((void**)p,N*16)); CK(cudaMalloc((void**)&oF,N*8)); gN=z.internalGuideLayerPixelSizeInBytes; fprintf(stderr,"internal guide %zu bytes per pixel\n",gN); if(gN){ CK(cudaMalloc(&g0,N*gN)); CK(cudaMalloc(&g1,N*gN)); }
    CK(optixDenoiserSetup(dn,0,W,H,st,stN,sc,scN)); return 0; }
API int ox_run(const float*c,const float*a,const float*n,const float*f,float*out,int first,float*ms){
    const auto F4=OPTIX_PIXEL_FORMAT_FLOAT4; CK(cudaMemcpy(oC,c,N*16,cudaMemcpyHostToDevice)); CK(cudaMemcpy(oA,a,N*16,cudaMemcpyHostToDevice)); CK(cudaMemcpy(oN,n,N*16,cudaMemcpyHostToDevice)); CK(cudaMemcpy(oF,f,N*8,cudaMemcpyHostToDevice));
    if(first) CK(cudaMemset(oF,0,N*8));
    gl.albedo=im(oA,16,F4); gl.normal=im(oN,16,F4); gl.flow=im(oF,8,OPTIX_PIXEL_FORMAT_FLOAT2); ly.input=im(oC,16,F4); ly.previousOutput=im(first?oC:oP,16,F4); ly.output=im(oO,16,F4);
    cudaEvent_t e0,e1; cudaEventCreate(&e0); cudaEventCreate(&e1); CK(cudaDeviceSynchronize()); cudaEventRecord(e0);
    CK(optixDenoiserComputeIntensity(dn,0,&ly.input,hi,sc,scN)); OptixDenoiserParams p={}; p.hdrIntensity=hi; p.temporalModeUsePreviousLayers=first?0:1; if(gN){ if(first) CK(cudaMemset(g0,0,N*gN)); gl.previousOutputInternalGuideLayer=im(g0,(int)gN,OPTIX_PIXEL_FORMAT_INTERNAL_GUIDE_LAYER); gl.outputInternalGuideLayer=im(g1,(int)gN,OPTIX_PIXEL_FORMAT_INTERNAL_GUIDE_LAYER); }
    CK(optixDenoiserInvoke(dn,0,&p,st,stN,&gl,&ly,1,0,0,sc,scN)); cudaEventRecord(e1); CK(cudaEventSynchronize(e1)); cudaEventElapsedTime(ms,e0,e1); cudaEventDestroy(e0); cudaEventDestroy(e1);
    CK(cudaMemcpy(out,oO,N*16,cudaMemcpyDeviceToHost)); std::swap(oO,oP); std::swap(g0,g1); return 0; }
// ---------------- SVGF, following SVGFPass of Falcor 8.0 line by line (default parameters: 4 iterations, feedback after the second)
#define D __device__ __forceinline__
D float3 xyz(float4 a){return make_float3(a.x,a.y,a.z);} D float lum(float3 c){return c.x*.2126f+c.y*.7152f+c.z*.0722f;}
D float4 operator*(float s,float4 a){return make_float4(s*a.x,s*a.y,s*a.z,s*a.w);} D float4 operator+(float4 a,float4 b){return make_float4(a.x+b.x,a.y+b.y,a.z+b.z,a.w+b.w);} D float2 operator*(float s,float2 a){return make_float2(s*a.x,s*a.y);} D float2 operator+(float2 a,float2 b){return make_float2(a.x+b.x,a.y+b.y);}
template<class T> D T ld(const T*p,int x,int y,int w,int h){ if(x<0||y<0||x>=w||y>=h){ T z={}; return z; } return p[(size_t)y*w+x]; }   // reads outside a texture return zero
D float2 octw(float2 v){ return make_float2((1-fabsf(v.y))*(v.x>=0?1.f:-1.f),(1-fabsf(v.x))*(v.y>=0?1.f:-1.f)); }
D float2 toOct(float3 n){ float s=1/(fabsf(n.x)+fabsf(n.y)+fabsf(n.z)); float2 p=make_float2(n.x*s,n.y*s); return n.z<0?octw(p):p; }
D float3 oct(float a,float b){ float3 n=make_float3(a,b,1-fabsf(a)-fabsf(b)); if(n.z<0){ float2 q=octw(make_float2(n.x,n.y)); n.x=q.x; n.y=q.y; } float l=1/sqrtf(n.x*n.x+n.y*n.y+n.z*n.z); return make_float3(n.x*l,n.y*l,n.z*l); }
D float wgt(float z,float zp,float pz,float3 n,float3 np,float pn,float l,float lp,float pl){ float wn=powf(fminf(fmaxf(n.x*np.x+n.y*np.y+n.z*np.z,0.f),1.f),pn); float wz=pz==0?0:fabsf(z-zp)/pz; float wl=fabsf(l-lp)/pl; return expf(-fmaxf(wl,0.f)-fmaxf(wz,0.f))*wn; }
struct S { int w,h; float4 *col,*alb,*emi,*nrm; float2 *lz,*mv,*fw; float4 *zn,*pzn,*ill,*pill,*tmp; float2 *mom,*pmom; float *hl,*phl; float4 *past; };
static S s;
#define PC 10.f
#define PN 128.f
#define AL .05f
#define AM .2f
#define PIX(name,args) __global__ void name args { int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y; if(x>=s.w||y>=s.h) return; size_t i=(size_t)y*s.w+x;
PIX(kPack,(S s)) float2 o=toOct(xyz(s.nrm[i])); s.zn[i]=make_float4(s.lz[i].x,s.lz[i].y,o.x,o.y); }
D bool ok(int cx,int cy,int w,int h,float Z,float Zp,float fz,float3 n,float3 np,float fn){ if(cx<1||cy<1||cx>w-1||cy>h-1) return false; if(fabsf(Zp-Z)/(fz+1e-2f)>10) return false; float a=n.x-np.x,b=n.y-np.y,c=n.z-np.z; if(sqrtf(a*a+b*b+c*c)/(fn+1e-2f)>16) return false; return true; }
PIX(kReproj,(S s))
    float3 c=xyz(s.col[i]),e=xyz(s.emi[i]),a=xyz(s.alb[i]); float3 il=make_float3((c.x-e.x)/fmaxf(a.x,.001f),(c.y-e.y)/fmaxf(a.y,.001f),(c.z-e.z)/fmaxf(a.z,.001f)); if(isnan(il.x)||isnan(il.y)||isnan(il.z)) il=make_float3(0,0,0);
    float mx=s.mv[i].x*s.w,my=s.mv[i].y*s.h,fn=s.fw[i].y; int px=(int)(x+mx+.5f),py=(int)(y+my+.5f); float2 z=make_float2(s.zn[i].x,s.zn[i].y); float3 n=oct(s.zn[i].z,s.zn[i].w);
    float4 pi={}; float2 pm={}; float hl=0; bool v[4],val=false; float fx=x+mx,fy=y+my;
    for(int k=0;k<4;k++){ float4 q=ld(s.pzn,(int)fx+(k&1),(int)fy+(k>>1),s.w,s.h); v[k]=ok(px,py,s.w,s.h,z.x,q.x,z.y,n,oct(q.z,q.w),fn); val|=v[k]; }
    if(val){ float X=fx-floorf(fx),Y=fy-floorf(fy),sw=0,w[4]={(1-X)*(1-Y),X*(1-Y),(1-X)*Y,X*Y}; for(int k=0;k<4;k++) if(v[k]){ int lx=(int)fx+(k&1),lyy=(int)fy+(k>>1); pi=pi+w[k]*ld(s.pill,lx,lyy,s.w,s.h); pm=pm+w[k]*ld(s.pmom,lx,lyy,s.w,s.h); sw+=w[k]; } val=sw>=.01f; float r=val?1/sw:0; pi=r*pi; pm=r*pm; }
    if(!val){ pi={}; pm={}; float nv=0; for(int b=-1;b<=1;b++) for(int d=-1;d<=1;d++){ float4 q=ld(s.pzn,px+d,py+b,s.w,s.h); if(ok(px,py,s.w,s.h,z.x,q.x,z.y,n,oct(q.z,q.w),fn)){ pi=pi+ld(s.pill,px+d,py+b,s.w,s.h); pm=pm+ld(s.pmom,px+d,py+b,s.w,s.h); nv+=1; } } if(nv>0){ val=true; pi=(1/nv)*pi; pm=(1/nv)*pm; } }
    if(val) hl=ld(s.phl,px,py,s.w,s.h); else { pi={}; pm={}; }
    hl=fminf(32.f,val?hl+1:1); float A=val?fmaxf(AL,1/hl):1,B=val?fmaxf(AM,1/hl):1; float l=lum(il); float2 m=make_float2(pm.x+(l-pm.x)*B,pm.y+(l*l-pm.y)*B);
    s.ill[i]=make_float4(pi.x+(il.x-pi.x)*A,pi.y+(il.y-pi.y)*A,pi.z+(il.z-pi.z)*A,fmaxf(0.f,m.y-m.x*m.x)); s.mom[i]=m; s.hl[i]=hl; }
PIX(kMom,(S s,float4*o))
    float h=s.hl[i]; float4 ic=s.ill[i]; float4 zc=s.zn[i]; if(!(h<4)||zc.x<0){ o[i]=ic; return; } float3 n=oct(zc.z,zc.w); float lc=lum(xyz(ic)),pz=fmaxf(zc.y,1e-8f)*3,sw=0; float3 si={}; float2 sm={};
    for(int b=-3;b<=3;b++) for(int d=-3;d<=3;d++){ int X=x+d,Y=y+b; if(X<0||Y<0||X>=s.w||Y>=s.h) continue; size_t j=(size_t)Y*s.w+X; float4 q=s.ill[j],zp=s.zn[j]; float w=wgt(zc.x,zp.x,pz*sqrtf((float)(d*d+b*b)),n,oct(zp.z,zp.w),PN,lc,lum(xyz(q)),PC); sw+=w; si.x+=q.x*w; si.y+=q.y*w; si.z+=q.z*w; sm=sm+w*s.mom[j]; }
    sw=fmaxf(sw,1e-6f); sm=(1/sw)*sm; o[i]=make_float4(si.x/sw,si.y/sw,si.z/sw,(sm.y-sm.x*sm.x)*4/h); }
PIX(kAtrous,(S s,const float4*I,float4*o,int step))
    const float K[3]={1,2/3.f,1/6.f}; float4 ic=I[i],zc=s.zn[i]; if(zc.x<0){ o[i]=ic; return; } float var=0; for(int b=-1;b<=1;b++) for(int d=-1;d<=1;d++) var+=ld(I,x+d,y+b,s.w,s.h).w*(b&&d?1/16.f:(b||d?1/8.f:1/4.f));
    float3 n=oct(zc.z,zc.w); float lc=lum(xyz(ic)),pl=PC*sqrtf(fmaxf(0.f,1e-10f+var)),pz=fmaxf(zc.y,1e-8f)*step,sw=1; float4 si=ic;
    for(int b=-2;b<=2;b++) for(int d=-2;d<=2;d++){ int X=x+d*step,Y=y+b*step; if((!b&&!d)||X<0||Y<0||X>=s.w||Y>=s.h) continue; size_t j=(size_t)Y*s.w+X; float4 q=I[j],zp=s.zn[j]; float w=wgt(zc.x,zp.x,pz*sqrtf((float)(d*d+b*b)),n,oct(zp.z,zp.w),PN,lc,lum(xyz(q)),pl)*K[abs(d)]*K[abs(b)]; sw+=w; si.x+=w*q.x; si.y+=w*q.y; si.z+=w*q.z; si.w+=w*w*q.w; }
    o[i]=make_float4(si.x/sw,si.y/sw,si.z/sw,si.w/(sw*sw)); }
PIX(kFinal,(S s,const float4*I,float4*o)) float4 a=s.alb[i],e=s.emi[i],q=I[i]; o[i]=make_float4(a.x*q.x+e.x,a.y*q.y+e.y,a.z*q.z+e.z,1); }
static float4 *pp[2];
API int sv_init(int w,int h){ W=w;H=h;N=(size_t)w*h; s.w=w; s.h=h;
    for(float4**p:{&s.col,&s.alb,&s.emi,&s.nrm,&s.zn,&s.pzn,&s.ill,&s.pill,&s.past,&s.tmp,&pp[0],&pp[1]}) CK(cudaMalloc((void**)p,N*16)); for(float2**p:{&s.lz,&s.mv,&s.fw,&s.mom,&s.pmom}) CK(cudaMalloc((void**)p,N*8)); for(float**p:{&s.hl,&s.phl}) CK(cudaMalloc((void**)p,N*4)); return 0; }
API int sv_run(const float*c,const float*a,const float*e,const float*n,const float*lz,const float*mv,const float*fw,float*out,int first,float*ms){
    const auto U=cudaMemcpyHostToDevice; CK(cudaMemcpy(s.col,c,N*16,U)); CK(cudaMemcpy(s.alb,a,N*16,U)); CK(cudaMemcpy(s.emi,e,N*16,U)); CK(cudaMemcpy(s.nrm,n,N*16,U)); CK(cudaMemcpy(s.lz,lz,N*8,U)); CK(cudaMemcpy(s.mv,mv,N*8,U)); CK(cudaMemcpy(s.fw,fw,N*8,U));
    if(first){ CK(cudaMemset(s.pzn,0,N*16)); CK(cudaMemset(s.past,0,N*16)); CK(cudaMemset(s.pmom,0,N*8)); CK(cudaMemset(s.phl,0,N*4)); }
    cudaEvent_t e0,e1; cudaEventCreate(&e0); cudaEventCreate(&e1); CK(cudaDeviceSynchronize()); cudaEventRecord(e0);
    dim3 b(8,8),g((W+7)/8,(H+7)/8); s.pill=s.past; kPack<<<g,b>>>(s); kReproj<<<g,b>>>(s); kMom<<<g,b>>>(s,pp[0]);
    for(int k=0;k<4;k++){ kAtrous<<<g,b>>>(s,pp[0],pp[1],1<<k); if(k==1) CK(cudaMemcpyAsync(s.past,pp[1],N*16,cudaMemcpyDeviceToDevice)); std::swap(pp[0],pp[1]); }
    kFinal<<<g,b>>>(s,pp[0],s.tmp); cudaEventRecord(e1); CK(cudaEventSynchronize(e1)); cudaEventElapsedTime(ms,e0,e1); cudaEventDestroy(e0); cudaEventDestroy(e1); CK(cudaGetLastError());
    CK(cudaMemcpy(out,s.tmp,N*16,cudaMemcpyDeviceToHost)); std::swap(s.mom,s.pmom); std::swap(s.hl,s.phl); std::swap(s.zn,s.pzn); return 0; }
