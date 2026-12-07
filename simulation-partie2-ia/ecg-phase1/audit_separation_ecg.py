from pathlib import Path
import collections as C, hashlib, json, os
import numpy as np
from scipy import signal
import wfdb

root=Path(os.environ["ECGW"])
src=root/"data/prepared"
dest=root/"data/prepared-audit"
dest.mkdir(exist_ok=True)
summary=json.loads((root/"results/ecg_dataset_summary.json").read_text())
def key(row):
    return row["db"], row["record"], row["start"]

def touches_noisy_channel(row, intervals, fs):
    start = row["start"] * fs
    stop = (row["start"] + 1024) * fs
    return any(a * 256 < stop and start < b * 256 for a, b in intervals)

def digest(array):
    return hashlib.sha256(array.tobytes()).hexdigest()

np.testing.assert_array_equal(np.asarray(summary["fir"], dtype=np.float32),
                              signal.firwin(32, 40, fs=256).astype(np.float32))
for name, coefficients in zip(("notch_b", "notch_a"), signal.iirnotch(50, 30, 256)):
    np.testing.assert_array_equal(np.asarray(summary[name], dtype=np.float32),
                                  coefficients.astype(np.float32))

all_rows={}
all_hashes={}
durations={}
spectra={}
for fold,info in summary["folds"].items():
    manifest=src/f"{fold}_windows.jsonl"
    rows=[json.loads(line) for line in manifest.open(encoding="utf-8")]
    records={(r["db"],r["record"]):r for r in info["records"]}
    durations_fold={}
    noisy_intervals={}
    for (db,r), record in records.items():
        if db!="mitdb": continue
        a=wfdb.rdann(str(root/"data/raw"/db/r),"atr")
        marks=[(int(t),int(s)) for t,s,y in zip(a.sample,a.subtype,a.symbol) if y=="~"]
        marks.append((int(record["samples"]),0))
        channel=record["channels"].index(record["selected_channel"])
        noisy_intervals[(db,r)]=[(a,b) for (a,s),(b,_) in zip(marks,marks[1:]) if s & (1 << channel)]
        intervals=[(a,b) for (a,s),(b,_) in zip(marks,marks[1:]) if s==-1]
        durations_fold[r]={"unreadable_seconds":[round((b-a)/record["fs"],3) for a,b in intervals],
         "full_4s_on_source_grid":sum(max(0,((b*256//record["fs"]-1024)//512)-(max(512,-(-a*256//(record["fs"]*512))*512)//512)+1) for a,b in intervals)}
    durations[fold]=durations_fold
    with np.load(src/f"{fold}.npz") as archive:
        X,Y=archive["x"],archive["y"]
    groups=C.defaultdict(list)
    for i,m in enumerate(rows):
        assert int(Y[i])==m["label"] and (m["db"],m["record"]) in records
        source_key=key(m)
        if "noise_record" not in m: groups[source_key].append(i)
    for m in rows:
        if "noise_record" in m:
            source_key=key(m)
            assert len(groups[source_key])==1
            assert rows[groups[source_key][0]]["label"]==m["original_label"]
        if m["label"]==3:
            assert m["noise_record"]=="em" and m["snr_after_filter_db"]<=2 and m["correlation"]<=0.65
    noisy_sources={k for k, indices in groups.items() if touches_noisy_channel(
        rows[indices[0]], noisy_intervals.get(k[:2], []), records[k[:2]]["fs"])}
    keep=[]
    removed_noise=C.Counter()
    removed_augmented=C.Counter()
    within=set()
    for i,m in enumerate(rows):
        if fold!="train" and "noise_record" in m:
            removed_augmented[m["label"]]+=1
            continue
        if key(m) in noisy_sources:
            removed_noise["derived" if "noise_record" in m else "original"]+=1
            continue
        h=digest(X[i])
        assert h not in within, (fold, "duplicate window", key(m))
        assert all_hashes.setdefault(h,fold)==fold
        within.add(h);keep.append(i)
    copied=[rows[i] for i in keep]
    if fold!="train":
        assert len({(m["db"],m["record"],m["start"]) for m in copied})==len(copied)
    np.savez_compressed(dest/f"{fold}.npz",x=X[keep],y=Y[keep])
    (dest/f"{fold}_windows.jsonl").write_text("".join(json.dumps(m)+"\n" for m in copied),encoding="utf-8")
    print(fold,dict(sorted(C.Counter(int(Y[i]) for i in keep).items())), "retirees",len(rows)-len(keep),flush=True)
    all_rows[fold]={"before":len(rows),"after":len(keep),"counts":dict(C.Counter(int(Y[i]) for i in keep))}
    all_rows[fold].update(removed_noise=dict(removed_noise), removed_augmentation=dict(removed_augmented))
    if fold=="demo":
        sequences=json.loads((root/"results/ecg_demo_sequences.json").read_text())
        with np.load(src/"demo_sequences.npz") as sequence_file:
            demo_x,demo_y=sequence_file["x"],sequence_file["y"]
        selected=[]
        for i,m in enumerate(sequences):
            expected_keys=[(m["db"],m["record"],m["start"]+j*m["stride"])
                           for j in range(len(demo_x[i]))]
            assert len(expected_keys)==3 and m["label"]==int(demo_y[i])
            excluded=False
            for j,k in enumerate(expected_keys):
                record=records[k[:2]]
                if touches_noisy_channel({"start":k[2]}, noisy_intervals.get(k[:2], []), record["fs"]):
                    excluded=True
                assert all_hashes.get(digest(demo_x[i,j]),"demo")=="demo", k
                if k in groups:
                    index,=groups[k]
                    assert int(Y[index])==m["label"] and np.array_equal(X[index],demo_x[i,j]), k
            if not excluded:
                selected.append(i)
        np.savez_compressed(dest/"demo_sequences.npz",x=demo_x[selected],y=demo_y[selected])
        all_rows[fold]["demo_sequences_retained"]=[sequences[i] for i in selected]
        (dest/"demo_sequences.json").write_text(json.dumps(all_rows[fold]["demo_sequences_retained"],indent=2)+"\n",encoding="utf-8")
    if fold=="test":
        original=[m for m in rows if m["label"]==2 and "noise_record" not in m]
        nst=[m for m in rows if m["label"]==2 and "noise_record" in m]
        rst=C.defaultdict(C.Counter)
        for m in original+nst: rst[m["record"]][m.get("noise_record","original")]+=1
        all_rows[fold]["old_ectopy_origins"]={k:dict(v) for k,v in rst.items()}
        all_rows[fold]["old_ectopy_augmented_unique_sources"]=len({(m["record"],m["start"]) for m in nst})
        all_rows[fold]["old_ectopy_augmentation_counts_per_source"]=dict(C.Counter(C.Counter((m["record"],m["start"]) for m in nst).values()))
        print(json.dumps(all_rows[fold]))
for a,g in summary["folds"].items():
    for b,h in summary["folds"].items():
        if a!=b: assert set(g["patient_groups"]).isdisjoint(h["patient_groups"])
record_hashes=[record["raw_signal_sha256"] for info in summary["folds"].values() for record in info["records"]]
assert len(record_hashes)==len(set(record_hashes))
r={"raw_record_hashes":len(record_hashes),"folds":all_rows,"unreadable_annotations":durations,"distinct_exact_window_hashes":len(all_hashes),
   "normalization":"per-window median subtraction, physical mV fixed scale; no dataset fit",
   "filter":{"fir":summary["fir"],"notch_b":summary["notch_b"],"notch_a":summary["notch_a"]},
   "known_groups_disjoint":True,"raw_class_3_added":False}
(dest/"audit.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
print(json.dumps(all_rows))
print("Retained window hashes:",len(all_hashes),"Raw record hashes:",len(record_hashes))


from pathlib import Path
import hashlib,json,os
import numpy as np
from prepare_ecg import load_record, classify_clean, preprocess, resample, normalize

root=Path(os.environ["ECGW"])
out=root/"data/prepared-audit"
report=json.loads((out/"audit.json").read_text())
sequences=json.loads((out/"demo_sequences.json").read_text())
with np.load(out/"demo_sequences.npz") as bundle:
    x,y=bundle["x"],bundle["y"]
for i, seq in enumerate(sequences):
    db, name = seq["db"], seq["record"]
    rec, ann, channel=load_record(root/"data",db,name)
    tags=[(int(t),a.strip("\x00 ").upper()) for t,s,a in zip(ann.sample,ann.symbol,ann.aux_note) if s=="+" and a.startswith("(")]
    ann.rhythm_positions=np.asarray([t for t,a in tags],dtype=np.int64)
    ann.rhythm_tags=[a for t,a in tags]
    ann.symbol_array=np.asarray(ann.symbol)
    samples=preprocess(resample(rec.p_signal[:,channel],int(rec.fs)))
    for j, window in enumerate(x[i]):
        start=seq["start"]+j*seq["stride"]
        stop=start+1024
        label, reason=classify_clean(start,stop,rec,ann,db,channel)
        assert label==seq["label"]==int(y[i]),(name,j,reason)
        np.testing.assert_array_equal(window[:,0],normalize(samples[start:stop]))
report["demo_raw_windows_verified"]=int(x.shape[0]*x.shape[1])
(out/"audit.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print(f"Verified from raw ECG: {len(sequences)} triplets, {report['demo_raw_windows_verified']} windows")

