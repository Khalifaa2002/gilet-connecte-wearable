"""Prepare ECG windows, evaluated independently of any classifier."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("MPLBACKEND", "Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal
import wfdb

from download_ecg import RECORDS

FS, WIDTH, STEP, SEED = 256, 1024, 512, 742
LABELS = ["normal", "fibrillation_auriculaire", "ectopie", "signal_inexploitable"]
FIR = signal.firwin(32, 40, fs=FS).astype(np.float32)
NOTCH_B, NOTCH_A = (a.astype(np.float32) for a in signal.iirnotch(50, 30, FS))
ECTOPIC = {"A","a","J","S","V","r"}
BEATS = set('NLRBAaJSVrFejnE/fQ?')
NORMAL_OR_ECTOPIC_RHYTHMS = {"(N","(B","(T","(SVTA","(VT","(VFL"}
# Prespecified limits bound storage and prevent long recordings from dominating.
PER_RECORD = 360
AUGMENT_EACH = 180
DEGRADE_EACH = 105
NOISE_NAMES = ("bw", "ma", "em")

def resample(x, initial_fs):
    gcd=math.gcd(FS,initial_fs)
    return signal.resample_poly(x,FS//gcd,initial_fs//gcd).astype(np.float32)

def preprocess(x):
    """Continuous causal notch and FIR, in mV, with fixed scale for all folds."""
    return signal.lfilter(FIR,[np.float32(1)],signal.lfilter(NOTCH_B,NOTCH_A,x)).astype(np.float32)

def normalize(x):
    # Common 1 mV scaling leaves amplitude and quality information available.
    return (x - np.median(x)).astype(np.float32)

def ratio_snr(clean,noise):
    return float(10*np.log10(np.mean(np.square(clean))/max(np.mean(np.square(noise)),1e-12)))

def db_noise(clean,noise,snr):
    signal_centered=clean-np.mean(clean)
    noise=noise-np.mean(noise)
    return noise*np.sqrt(np.mean(signal_centered**2)/(np.mean(noise**2)*10**(snr/10)))

def load_record(root,db,name):
    rec=wfdb.rdrecord(str(root/"raw"/db/name))
    annotations=wfdb.rdann(str(root/"raw"/db/name),"atr")
    fs=int(rec.fs)
    assert fs=={"afdb":250,"mitdb":360}[db] and set(rec.units)=={"mV"}
    channel=rec.sig_name.index("MLII") if "MLII" in rec.sig_name else 0
    return rec,annotations,channel

def classify_clean(start,stop,record,ann,db,channel):
    fs=int(record.fs)
    lo,hi=start*fs/FS,stop*fs/FS
    symbols=ann.symbol_array
    idx=np.searchsorted(ann.sample,[lo,hi],side="left")
    left,right=map(int,idx)
    inside=symbols[left:right]
    if any(x in {"~","|"} for x in inside):
        return None,"qualite_annotee"
    raw=record.p_signal[math.ceil(lo):math.ceil(hi),channel]
    if not np.isfinite(raw).all():
        return None,"non_fini"
    # Strong flatline only, to avoid re-labeling mildly noisy ECG.
    if np.any(np.ptp(raw[:len(raw)//fs*fs].reshape(-1,fs),axis=1) < 0.005):
        return None,"segment_plat_exclu"
    begin=np.searchsorted(ann.rhythm_positions,lo,side="right")-1
    if begin<0 or (begin+1<len(ann.rhythm_positions) and ann.rhythm_positions[begin+1]<hi):
        return None,"rythme_inconnu_ou_transition"
    rhythm=ann.rhythm_tags[begin]
    if rhythm=="(AFIB":
        if any(x in ECTOPIC for x in inside):
            return None,"FA_et_ectopie"
        return 1,None
    if db=="afdb":
        # AFDB N means all other rhythms. It does not provide verified normal
        # beat labels, so use AFDB only for explicitly annotated AF.
        return None,"AFDB_hors_FA"
    beats=[x for x in inside if x in BEATS]
    if rhythm in NORMAL_OR_ECTOPIC_RHYTHMS and any(x in ECTOPIC for x in beats):
        return (2,None) if all(x in ECTOPIC|{"N"} for x in beats) else (None,"battements_mixtes")
    if rhythm=="(N" and len(beats)>=2 and all(x=="N" for x in beats):
        return 0,None
    return None,"autre_rythme_ou_battement"

def inspect_record(root,db,name,rng):
    rec,ann,channel=load_record(root,db,name)
    known=[(int(pos),aux.strip("\x00 ").upper()) for pos,sym,aux in
           zip(ann.sample,ann.symbol,ann.aux_note) if sym=="+" and aux.startswith("(")]
    ann.rhythm_positions=np.asarray([x for x,_ in known],dtype=np.int64)
    ann.rhythm_tags=[x for _,x in known]
    ann.symbol_array=np.asarray(ann.symbol)
    x=resample(rec.p_signal[:,channel],int(rec.fs))
    y=preprocess(x)
    by_label={i:[] for i in range(3)}
    exclusions=Counter()
    for start in range(STEP,len(x)-WIDTH-STEP+1,STEP):
        label,excluded=classify_clean(start,start+WIDTH,rec,ann,db,channel)
        if label is None: exclusions[excluded]+=1
        else: by_label[label].append(start)
    rows=[]
    for label,starts in by_label.items():
        indexes=sorted(rng.choice(starts,min(len(starts),PER_RECORD),replace=False).tolist())
        for start in indexes:
            waves=x[start-STEP:start+WIDTH].copy(), y[start:start+WIDTH].copy()
            rows.append((waves,label,{"db":db,"record":name,"start":start,"label":label,
                                        "patient_group": db+":"+("201_202" if db=="mitdb" and name in {"201","202"} else name)}))
    meta={"db":db,"record":name,"fs":int(rec.fs),"channels":rec.sig_name,"selected_channel":rec.sig_name[channel],
          "samples":rec.sig_len,"annotation":"atr","rhythms":sorted(set(ann.rhythm_tags)),
          "beat_labels":sorted(set(ann.symbol)),"exclusions":dict(exclusions),
          "clean_eligible":{k:len(v) for k,v in by_label.items()},
          "raw_signal_sha256":hashlib.sha256(np.ascontiguousarray(rec.p_signal).tobytes()).hexdigest()}
    # Sparse raw-time fingerprints for exact cross-record matches on either lead.
    signatures=set()
    for offset in range(0,rec.sig_len-int(rec.fs)*4+1,int(rec.fs)*30):
        for j in range(rec.n_sig):
            physical=rec.p_signal[offset:offset+int(rec.fs)*4,j]
            if np.isfinite(physical).all() and np.ptp(physical)>.05:
                segment=np.rint(resample(physical,int(rec.fs))*1000).astype("<i4")
                signatures.add(hashlib.sha256(segment.tobytes()).hexdigest())
    return rows,meta,signatures,by_label,y

def load_noise(root):
    result={}
    for name in NOISE_NAMES:
        rec=wfdb.rdrecord(str(root/"raw/nstdb"/name))
        assert rec.fs==360 and set(rec.units)=={"mV"}
        result[name]=resample(rec.p_signal[:,0],360)
    return result

def augment(clean,noise,bounds,rng,degrade,count,noise_usage):
    result=[]
    # Match nuisance sources and selected SNRs in every fold.
    for attempt in range(count*20):
        if len(result)==count: break
        raw,filtered=clean[attempt%len(clean)][0]
        row=clean[attempt%len(clean)][2].copy()
        name="em" if degrade else NOISE_NAMES[attempt%3]
        low,high=bounds[name]
        start=int(rng.integers(low,high-len(raw)+1))
        raw_noise=noise[name][start:start+len(raw)]
        if np.std(raw_noise)<0.0001: continue
        snr=float(rng.choice([0,3,6] if degrade else [0,6,12,18,24]))
        noise_scaled=db_noise(raw[STEP:],raw_noise[STEP:],snr)
        factor=np.std(noise_scaled)/np.std(raw_noise[STEP:])
        filtered_noise=preprocess(factor*(raw_noise-np.mean(raw_noise[STEP:])))[STEP:]
        mixed=filtered+filtered_noise
        actual=ratio_snr(filtered-np.mean(filtered),(mixed-filtered)-np.mean(mixed-filtered))
        corr=float(np.corrcoef(filtered,mixed)[0,1])
        # Severe contamination needs BOTH low post-filter SNR and low
        # correspondence to the clean trace. Intermediate cases are rejected.
        if degrade:
            if not (actual<=2 and corr<=0.65): continue
            label=3
        else:
            if not (actual>=3 and corr>=0.75): continue
            label=row["label"]
        row.update(label=label,original_label=clean[attempt%len(clean)][1],
                   noise_record=name,noise_start=start,noise_stop=start+len(raw),
                   snr_target_db=snr,snr_after_filter_db=actual,correlation=corr)
        noise_usage[name].append((start,start+len(raw)))
        result.append((normalize(mixed),label,row))
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--results",type=Path,required=True)
    args=parser.parse_args()
    args.results.mkdir(parents=True,exist_ok=True)
    output=args.data/"prepared"
    output.mkdir(exist_ok=True)
    noise=load_noise(args.data)
    rng=np.random.default_rng(SEED)
    masks=[]; groups=[]; file_set=set(); raw_hashes={}
    signatures={}; window_sigs={}
    folds={}
    for fold_ix,(fold,dbs) in enumerate(RECORDS.items()):
        clean=[]; info=[]; fold_groups=set()
        demo_sequences=[]
        bounds={}
        for name,raw_noise in noise.items():
            region=len(raw_noise)//4
            bounds[name]=(fold_ix*region+WIDTH,(fold_ix+1)*region-WIDTH)
        for db, names in dbs.items():
            for rec in names.split():
                assert (db,rec) not in file_set
                file_set.add((db,rec))
                print(f"{fold}: {db}/{rec}",flush=True)
                rows, metadata, sig, eligible, filtered=inspect_record(args.data,db,rec,rng)
                if fold=="demo":
                    for label in range(3):
                        candidates=set(eligible[label])
                        start=next((pos for pos in eligible[label] if pos+STEP in candidates and pos+2*STEP in candidates),None)
                        if start is not None and sum(row[0]["label"]==label for row in demo_sequences)<2:
                            demo_sequences.append(({"db":db,"record":rec,"label":label,"start":start,"stride":STEP},
                                                   np.stack([normalize(filtered[i:i+WIDTH]) for i in (start,start+STEP,start+2*STEP)])))
                del filtered
                raw_id=metadata["raw_signal_sha256"]
                assert raw_id not in raw_hashes, (db,rec,raw_hashes[raw_id])
                raw_hashes[raw_id]=(db,rec)
                for signature in sig:
                    previous=signatures.setdefault(signature,fold)
                    assert previous==fold, ("overlapping ECG signature",db,rec,previous)
                fold_groups.add(db+":"+("201_202" if db=="mitdb" and rec in {"201","202"} else rec))
                clean.extend(rows); info.append(metadata)
        assert all(fold_groups.isdisjoint(g) for g in groups)
        groups.append(fold_groups)
        by_class={k:[row for row in clean if row[1]==k] for k in range(3)}
        assert all(by_class.values()), (fold, {k:len(v) for k,v in by_class.items()})
        examples=[(normalize(y),label,meta) for (_,y),label,meta in clean]
        usage={k:[] for k in noise}
        for label,rows in by_class.items():
            rng.shuffle(rows)
            examples.extend(augment(rows,noise,bounds,rng,False,AUGMENT_EACH,usage))
            examples.extend(augment(rows,noise,bounds,rng,True,DEGRADE_EACH,usage))
        for name, intervals in usage.items():
            assert all(bounds[name][0]<=a<b<=bounds[name][1] for a,b in intervals)
        masks.append(bounds)
        rng.shuffle(examples)
        x=np.stack([row[0] for row in examples]).reshape(-1,WIDTH,1)
        y=np.asarray([row[1] for row in examples],dtype=np.uint8)
        assert x.shape==(len(y),WIDTH,1) and np.isfinite(x).all()
        counts=Counter(map(int,y))
        assert set(counts)=={0,1,2,3}
        for row in x:
            h=hashlib.sha256(row.tobytes()).hexdigest()
            old=window_sigs.setdefault(h,fold)
            assert old==fold,("duplicate prepared window",fold,old)
        np.savez_compressed(output/f"{fold}.npz",x=x,y=y)
        manifest=[e[2] for e in examples]
        (output/f"{fold}_windows.jsonl").write_text("".join(json.dumps(x)+"\n" for x in manifest),encoding="utf-8")
        folds[fold]={"records":info,"patient_groups":sorted(fold_groups),"counts":dict(counts),
                     "kind_counts":{str(k): dict(Counter("NST_"+m["noise_record"] if "noise_record" in m else "original"
                                        for m in manifest if m["label"]==k)) for k in range(4)},
                     "noise_bounds":bounds}
        if fold=="demo":
            assert {m["label"] for m,x in demo_sequences} == {0,1,2}
            assert sum(m["label"]==1 for m,x in demo_sequences)==2
            for m, sequence in demo_sequences:
                for wave in sequence:
                    key=hashlib.sha256(wave.tobytes()).hexdigest()
                    assert window_sigs.get(key,"demo")=="demo"
            np.savez_compressed(output/"demo_sequences.npz",x=np.stack([x for m,x in demo_sequences])[...,None],
                                y=np.asarray([m["label"] for m,x in demo_sequences],dtype=np.uint8))
            (args.results/"ecg_demo_sequences.json").write_text(json.dumps([m for m,x in demo_sequences],indent=2)+"\n",encoding="utf-8")
            indices=[next(i for i,v in enumerate(y) if v==k and ((k==3)==("noise_record" in manifest[i]))) for k in range(4)]
            fig,axes=plt.subplots(4,1,figsize=(11,8),layout="constrained")
            for k,(ax,i) in enumerate(zip(axes,indices)):
                m=manifest[i]
                ax.plot(np.arange(WIDTH)/FS,x[i,:,0],linewidth=.9)
                variant=f" + NST {m['noise_record']}, SNR cible {m['snr_target_db']:.0f} dB" if "noise_record" in m else ""
                ax.set_title(f"{LABELS[k]} | {m['db']}/{m['record']} | {m['start']/FS:g} s{variant}",loc="left")
                ax.set_ylabel("mV")
                ax.grid(alpha=.2)
            axes[-1].set_xlabel("Temps (s)")
            fig.savefig(args.results/"ecg_exemples.png",dpi=150)
            plt.close(fig)
            (args.results/"ecg_exemples_sources.json").write_text(json.dumps([manifest[i] for i in indices],indent=2)+"\n",encoding="utf-8")
        print(f"{fold}: {len(info)} records; {len(fold_groups)} groups; {dict(sorted(counts.items()))}",flush=True)
    for i,a in enumerate(masks):
        for j,b in enumerate(masks):
            if i<j: assert all(a[n][1]<b[n][0] for n in noise)
    summary={"seed":SEED,"sample_rate":FS,"window_samples":WIDTH,"stride":STEP,
             "label_names":LABELS,"fir":FIR.tolist(),"notch_b":NOTCH_B.tolist(),"notch_a":NOTCH_A.tolist(),
             "separation":{"groups_disjoint":True,"files_unique":len(file_set),"raw_hashes_unique":len(raw_hashes),
                           "sparse_signatures_checked":len(signatures),"prepared_hashes":len(window_sigs),
                           "noise_intervals_disjoint":True,"cross_database_patient_identity":"not provided"},
             "size_prepared_bytes":sum(i.stat().st_size for i in output.iterdir() if i.is_file()),"folds":folds}
    (args.results/"ecg_dataset_summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print("Prepared bytes:",summary["size_prepared_bytes"])
if __name__=="__main__":
    main()

