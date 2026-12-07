#include "cnn_native.h"
#include <cstdio>
#include <cstdlib>
int main(){
 FILE* f=fopen("reference.bin","rb");
 if(!f)return 2;
 int8_t x[1024],ref[4],got[4];
 int n=0, mismatch=0, classes=0, maxError=0;
 while(fread(x,1,sizeof x,f)==sizeof x){
  if(fread(ref,1,4,f)!=4)return 2;
  ecg::infer(x,got);
  if(ecg::argmax(ref)!=ecg::argmax(got))++classes;
  for(int c=0;c<4;++c){int d=abs(int(ref[c])-got[c]);if(d>maxError)maxError=d;if(d)++mismatch;}
  if(n<4)printf("case %d: %d / %d\n",n,ecg::argmax(ref),ecg::argmax(got));
  ++n;
 }
 fclose(f);
 printf("windows=%d output_differences=%d class_differences=%d max_lsb=%d\n",n,mismatch,classes,maxError);
 return n!=3026||classes||maxError>1;
}
