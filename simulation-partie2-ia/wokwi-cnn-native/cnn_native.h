#pragma once
#include <stdint.h>
#include "cnn_weights.h"
#include "cnn_mean.h"

namespace ecg {
inline int clamp(int x,int lo) { return x<lo?lo:(x>127?127:x); }
inline int requant(int x,int32_t m,int shift) {
  const int left=shift>0?shift:0, right=shift<0?-shift:0;
  const int64_t product=int64_t(x)*(int64_t(1)<<left)*m;
  const int high=int((product+(product>=0?(int64_t(1)<<30):1-(int64_t(1)<<30)))/(int64_t(1)<<31));
  const int mask=(1<<right)-1;
  return (high>>right)+((high&mask)>((mask>>1)+(high<0)));
}
inline void conv(const int8_t* in,int8_t* out,int width,int length,int ic,int oc,int kernel,int padding,int iz,int oz,
                 const int8_t* weights,const int32_t* bias,const int32_t* mul,const int32_t* shift) {
  for(int t=0;t<length;++t) for(int c=0;c<oc;++c) {
    int acc=bias[c];
    for(int k=0;k<kernel;++k) {
      const int pos=2*t+k-padding;
      if(pos<0||pos>=width) continue;
      for(int j=0;j<ic;++j) acc+=(int(in[pos*ic+j])-iz)*weights[(c*kernel+k)*ic+j];
    }
    out[t*oc+c]=int8_t(clamp(requant(acc,mul[c],shift[c])+oz,oz));
  }
}
inline int argmax(const int8_t* p) {
  int best=0;
  for(int i=1;i<4;++i) if(p[i]>p[best]) best=i;
  return best;
}
inline void infer(const int8_t* input,int8_t* output) {
  static int8_t a[4000],b[4000];
#include "cnn_calls.h"
  int8_t pooled[32],logits[4];
  for(int c=0;c<32;++c) {
    int sum=0;
    for(int t=0;t<63;++t) sum+=int(b[t*32+c])-meanInZero;
    int lo=0,hi=255;
    while(lo<hi) {
      const int mid=(lo+hi)/2;
      if(sum>=meanThreshold[mid]) lo=mid+1;
      else hi=mid;
    }
    const int scaled=lo;
    pooled[c]=int8_t(clamp(scaled+meanOutZero,-128));
  }
  for(int c=0;c<4;++c) {
    int acc=b4[c];
    for(int j=0;j<32;++j) acc+=(int(pooled[j])-denseInZero)*w4[c*32+j];
    const int bits=31-s4[c]; const int value=int((int64_t(acc)*m4[c]+(int64_t(1)<<(bits-1)))>>bits); logits[c]=int8_t(clamp(value+denseOutZero,-128));
  }
  const int maxLogit=logits[argmax(logits)];
  double e[4],sum=0;
  for(int c=0;c<4;++c) { e[c]=softExp[maxLogit-logits[c]]; sum+=e[c]; }
  for(int c=0;c<4;++c) output[c]=int8_t(clamp(int(e[c]*256/sum+0.5)-128,-128));
}
}

