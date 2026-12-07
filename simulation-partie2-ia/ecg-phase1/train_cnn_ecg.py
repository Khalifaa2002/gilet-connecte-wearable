import os
os.environ["TF_NUM_INTRAOP_THREADS"]="3"
os.environ["TF_NUM_INTEROP_THREADS"]="1"
from pathlib import Path
import json, numpy as np, tensorflow as tf
from sklearn.metrics import confusion_matrix, classification_report
from verifier_cnn import build_model
root=Path(__file__).parent
out=root/"cnn-export"
out.mkdir(exist_ok=True)
audit=root/"data/prepared-audit"
old=root/"data/prepared"
summary=json.loads((root/"results/ecg_dataset_summary.json").read_text())
folds=summary["folds"]
for i,a in enumerate(folds):
 for b in list(folds)[i+1:]:
  assert set(folds[a]["patient_groups"]).isdisjoint(folds[b]["patient_groups"])
  for n,(lo,hi) in folds[a]["noise_bounds"].items():
   blo,bhi=folds[b]["noise_bounds"][n]
   assert hi<=blo or bhi<=lo
rng=np.random.default_rng(742)
def load(f):
 with np.load(audit/f"{f}.npz") as d: x,y=d["x"],d["y"]
 if f=="train": return x,y,np.ones(len(y),bool)
 good={(m["db"],m["record"],m["start"]) for m in map(json.loads,(audit/f"{f}_windows.jsonl").read_text().splitlines())}
 rows=list(map(json.loads,(old/f"{f}_windows.jsonl").read_text().splitlines()))
 idx=[]
 for i,m in enumerate(rows):
  if m["label"]==3 and (m["db"],m["record"],m["start"]) in good:
   lo,hi=folds[f]["noise_bounds"][m["noise_record"]]
   assert lo<=m["noise_start"]<m["noise_stop"]<=hi
   idx.append(i)
 assert idx
 with np.load(old/f"{f}.npz") as d:
  ox=d["x"][idx]
 (out/f"{f}_degraded.json").write_text(json.dumps([rows[i] for i in idx],indent=2))
 return np.concatenate([x,ox]),np.r_[y,np.full(len(idx),3)],np.arange(len(y)+len(idx))<len(y)
x,y,_=load("train")
v,vy,_=load("val")
tf.keras.utils.set_random_seed(742)
m=build_model()
assert m.count_params()==6548
m.compile(optimizer="adam",loss="sparse_categorical_crossentropy",metrics=["accuracy"])
weights={i:len(y)/(4*int(np.sum(y==i))) for i in range(4)}
h=m.fit(x,y,validation_data=(v,vy),batch_size=16,epochs=20,class_weight=weights,callbacks=[tf.keras.callbacks.EarlyStopping(monitor="val_loss",patience=3,restore_best_weights=True)],verbose=2)
m.save(out/"cnn_fp32.keras")
converter=tf.lite.TFLiteConverter.from_keras_model(m)
converter.optimizations=[tf.lite.Optimize.DEFAULT]
def rep():
 for c in range(4):
  for i in rng.choice(np.flatnonzero(y==c),50,replace=False): yield [x[i:i+1]]
converter.representative_dataset=rep
converter.target_spec.supported_ops=[tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
converter.inference_input_type=converter.inference_output_type=tf.int8
blob=converter.convert()
(out/"cnn_int8.tflite").write_bytes(blob)
inter=tf.lite.Interpreter(model_content=blob,num_threads=1)
inter.allocate_tensors()
inp=inter.get_input_details()[0]; op=inter.get_output_details()[0]
scale,z=inp["quantization"]
def quant(a): return np.clip(np.rint(a/scale+z),-128,127).astype(np.int8)
def infer(a):
 inter.set_tensor(inp["index"],a[None])
 inter.invoke()
 return int(np.argmax(inter.get_tensor(op["index"])))
report={"history":h.history,"models":{},"tflite_ops":[i["op_name"] for i in inter._get_ops_details()]}
xx,yy,orig=load("test")
for name,pred in (("FP32",np.argmax(m.predict(xx,batch_size=16,verbose=0),axis=1)),("INT8",np.array([infer(a) for a in quant(xx)]))):
 report["models"][name]={k:{"matrix":confusion_matrix(yy[b],pred[b],labels=range(4)).tolist(),"metrics":classification_report(yy[b],pred[b],labels=list(range(4)),zero_division=0,output_dict=True)} for k,b in (("original",orig),("degraded",~orig),("all",np.ones(len(orig),bool)))}
dx,dy,do=load("demo")
with np.load(audit/"demo_sequences.npz") as d:
 cases=[d["x"][np.flatnonzero(d["y"]==i)[0],0] for i in range(3)]
cases.append(dx[np.flatnonzero(~do)[0]])
cases=quant(np.stack(cases))
report["demo_predictions"]=[infer(a) for a in cases]
(out/"metrics.json").write_text(json.dumps(report,indent=2))
def arr(values):return ",\n".join(",".join(map(str,values[i:i+24])) for i in range(0,len(values),24))
(out/"cnn_ecg_data.h").write_text("#pragma once\n#include <stdint.h>\nalignas(16) static const unsigned char cnnModel[]={\n"+arr(list(blob))+"\n};\nstatic const int8_t cnnCases[4][1024]={\n"+",\n".join("{\n"+arr(a.ravel().tolist())+"\n}" for a in cases)+"\n};\n")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import ConfusionMatrixDisplay
fig,axs=plt.subplots(1,2,figsize=(10,4),layout="constrained")
for ax,name in zip(axs,report["models"]):
 ConfusionMatrixDisplay(np.array(report["models"][name]["all"]["matrix"]),display_labels=["Normal","FA","Ectopie","Dégradé"]).plot(ax=ax,colorbar=False)
 ax.set_title(name)
fig.savefig(out/"confusion.png",dpi=160)
print(json.dumps({k:v["all"]["metrics"]["accuracy"] for k,v in report["models"].items()}),report["demo_predictions"],flush=True)

