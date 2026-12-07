"""Validate the proposed architecture without fitting any parameters."""
from pathlib import Path
import argparse
import math
import os

os.environ.setdefault("TF_NUM_INTRAOP_THREADS", "4")
os.environ.setdefault("TF_NUM_INTEROP_THREADS", "2")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import numpy as np
import tensorflow as tf

def build_model():
    k=tf.keras
    inputs=k.Input((1024,1),name="ecg_256_hz")
    x=k.layers.Cropping1D((9,9),name="crop")(inputs)
    for filters,kernel,pad in ((8,7,"valid"),(16,5,"same"),(32,5,"same"),(32,3,"same")):
        x=k.layers.Conv1D(filters,kernel,strides=2,padding=pad,activation="relu")(x)
    x=k.layers.GlobalAveragePooling1D()(x)
    return k.Model(inputs,k.layers.Dense(4,activation="softmax")(x),name="trail_vest_cnn")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    tf.keras.utils.set_random_seed(742)
    model=build_model()
    ops=[]
    shapes=[]
    for layer in model.layers:
        if isinstance(layer,(tf.keras.layers.Conv1D,tf.keras.layers.Dense)):
            ops.append(math.prod(layer.kernel.shape)*math.prod(layer.output.shape[1:-1]))
            shapes.append(tuple(layer.output.shape[1:]))
    assert shapes==[(500,8),(250,16),(125,32),(63,32),(4,)]
    assert model.count_params()==6548 and sum(ops)==701664
    x=np.linspace(-1,1,1024,dtype=np.float32).reshape(1,1024,1)
    scores=model(x,training=False).numpy()
    assert scores.shape==(1,4) and np.isfinite(scores).all()
    np.testing.assert_allclose(scores.sum(axis=1),1,atol=1e-6)
    summary=[]
    model.summary(print_fn=summary.append)
    text="\n".join(summary)+f"\nMAC par couche: {ops}\nMAC total: {sum(ops)}\nTest technique (poids initiaux): {scores.tolist()}\n"
    args.out.write_text(text,encoding="utf-8")
    print(f"PASS: {model.count_params()} parameters, {sum(ops)} MAC, input (1, 1024, 1), output {scores.shape}")

if __name__=="__main__":
    main()

