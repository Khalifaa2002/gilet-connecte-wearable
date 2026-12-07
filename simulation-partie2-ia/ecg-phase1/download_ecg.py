from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
import hashlib, json
# Membership fixed before downloading, cutting, filtering or mixing.
RECORDS = {
 "train": {"mitdb":"100 101 106 109 114 116 118 119 200 201 202 205 208 221 223 233", "afdb":"04015 04043 04126 04746"},
 "val":   {"mitdb":"103 107 203 207 228", "afdb":"05121 06426"},
 "test":  {"mitdb":"117 121 210 219 234", "afdb":"06995 07162"},
 "demo":  {"mitdb":"112 123 213 231 232 105", "afdb":"07859 07910"},
}
VERSIONS={"mitdb":"1.0.0","afdb":"1.0.0","nstdb":"1.0.0"}
def fetch(root, db, rec, ext):
    folder=root/"raw"/db
    folder.mkdir(parents=True,exist_ok=True)
    name=f"{rec}.{ext}"
    path=folder/name
    url=f"https://physionet.org/files/{db}/{VERSIONS[db]}/{name}"
    if not path.is_file():
        import shutil, time
        for attempt in range(3):
            try:
                with urlopen(url,timeout=50) as inp, path.with_suffix(f".{ext}.partial").open("wb") as out:
                    shutil.copyfileobj(inp,out,length=262144)
                path.with_suffix(f".{ext}.partial").replace(path)
                break
            except OSError:
                if attempt==2: raise
                time.sleep(attempt+1)
    with path.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    return {"database":db,"record":rec,"file":name,"bytes":path.stat().st_size,"sha256":digest,"url":url}

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--data",type=Path,required=True)
    root=parser.parse_args().data
    inputs=[(db,r,ext) for fold in RECORDS.values() for db, recs in fold.items()
            for r in recs.split() for ext in ("hea","atr","dat")]
    inputs += [("nstdb",r,e) for r in ("bw","ma","em") for e in ("hea","dat")]
    with ThreadPoolExecutor(max_workers=6) as pool:
        entries=list(pool.map(lambda t: fetch(root,*t), inputs))
    (root/"raw_manifest.json").write_text(json.dumps(entries,indent=2)+"\n", encoding="utf-8")
    print(f"PhysioNet: {len(entries)} files; {sum(x['bytes'] for x in entries):,} bytes",flush=True)
if __name__=="__main__":
    main()

