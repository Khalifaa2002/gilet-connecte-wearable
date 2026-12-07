from pathlib import Path
import math,re,numpy as np,tensorflow as tf
from tensorflow.lite.python import schema_py_generated as s
r=Path(__file__).parent
d=r/'native-cnn';d.mkdir(exist_ok=True)
blob=(r/'cnn-export/cnn_int8.tflite').read_bytes()
m=s.ModelT.InitFromObj(s.Model.GetRootAsModel(blob,0));g=m.subgraphs[0]
def q(i):
 t=g.tensors[i].quantization
 return t.scale.astype(float),t.zeroPoint
def buf(i,dt):return np.frombuffer(m.buffers[g.tensors[i].buffer].data.tobytes(),dt)
def mq(x):
 f,e=math.frexp(x);n=int(f*2**31+.5)
 return (n//2,e+1) if n==2**31 else (n,e)
def arr(name,v,typ='int32_t'):
 values=[str(a) for a in v]
 return 'static const '+typ+' '+name+'[]={\n'+',\n'.join(','.join(values[i:i+24]) for i in range(0,len(values),24))+'\n};\n'
code='#pragma once\n#include <stdint.h>\n'
calls=[]
count=0
for n,o in enumerate(o for o in g.operators if m.operatorCodes[o.opcodeIndex].builtinCode in (s.BuiltinOperator.CONV_2D,s.BuiltinOperator.FULLY_CONNECTED)):
 i,w,b=map(int,o.inputs);j=int(o.outputs[0])
 a,az=q(i);v,vz=q(w);z,zz=q(j);assert not any(vz)
 assert np.allclose(q(b)[0],a[0]*v,rtol=2e-7)
 W,B=buf(w,np.int8),buf(b,'<i4');count+=len(W)+len(B)
 mult,shift=zip(*(mq(a[0]*f/z[0]) for f in np.broadcast_to(v,(len(B),))))
 for label,values,typ in [('w',W,'int8_t'),('b',B,'int32_t'),('m',mult,'int32_t'),('s',shift,'int32_t')]:code+=arr(f'{label}{n}',values,typ)
 if n<4:
  _,_,ln,ic=g.tensors[i].shape;_,_,k,_=g.tensors[w].shape; _,_,out,oc=g.tensors[j].shape
  pad=max(0,((out-1)*2+k-ln)//2) if o.builtinOptions.padding==0 else 0
  calls.append(f'conv({["input+9","a","b","a"][n]}, {["a","b","a","b"][n]}, {ln},{out},{ic},{oc},{k},{pad},{az[0]},{zz[0]},w{n},b{n},m{n},s{n});')
 else:
  code+=f'constexpr int denseInZero={az[0]}, denseOutZero={zz[0]};\n'
  code+=arr('softExp',[format(math.exp(-x*z[0]),'.16g') for x in range(256)],'double')
assert count==6548
o=next(o for o in g.operators if m.operatorCodes[o.opcodeIndex].builtinCode==s.BuiltinOperator.MEAN)
a,az=q(o.inputs[0]);z,zz=q(o.outputs[0]);mu,sh=mq(a[0]/z[0])
code+=f'constexpr int meanInZero={az[0]},meanOutZero={zz[0]},meanMul={mu},meanShift={sh};\n'
(d/'cnn_weights.h').write_text(code)
(d/'cnn_calls.h').write_text('\n'.join(calls))
src=(r/'cnn-export/cnn_ecg_data.h').read_text()
cases=np.array(list(map(int,re.findall(r'-?\d+',src.split('[4][1024]={',1)[1]))),dtype=np.int8).reshape(4,1024)
(d/'cnn_ecg_data.h').write_text('#pragma once\n#include <stdint.h>\n'+ 'static const int8_t cnnCases[4][1024]={\n'+',\n'.join('{'+','.join(map(str,a))+'}' for a in cases)+'\n};\n')
import flatbuffers
def submodel(first,last,inp,out):
 g.operators=operators[first:last]
 g.inputs=np.array([inp],dtype=np.int32);g.outputs=np.array([out],dtype=np.int32)
 b=flatbuffers.Builder(0);b.Finish(m.Pack(b),file_identifier=b'TFL3')
 it=tf.lite.Interpreter(model_content=bytes(b.Output()),experimental_op_resolver_type=tf.lite.experimental.OpResolverType.BUILTIN_REF)
 it.allocate_tensors();return it
operators=g.operators
j=next(i for i,o in enumerate(operators) if m.operatorCodes[o.opcodeIndex].builtinCode==s.BuiltinOperator.MEAN)
it=submodel(j,j+1,32,33)
values=[]
for start in range(0,63*255+1,32):
 sums=np.minimum(np.arange(start,start+32),63*255)
 x=np.clip(sums[None,:]-255*np.arange(63)[:,None],0,255).astype(np.int16)-128
 it.set_tensor(32,x[None].astype(np.int8));it.invoke();values.extend(it.get_tensor(33).ravel())
lut=np.asarray(values[:63*255+1]);assert np.all(lut[1:]>=lut[:-1])
thresholds=[int(np.searchsorted(lut,v)) for v in range(-127,128)]
(d/'cnn_mean.h').write_text(arr('meanThreshold',thresholds,'uint16_t'))
print('thresholds',thresholds[:12])

