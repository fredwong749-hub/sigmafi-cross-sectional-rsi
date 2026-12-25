#!/usr/bin/env python3
"""Download ZipLime core datasets at pinned revisions into warehouse/raw.
Resumable: cached files with correct size are skipped."""
import json, os, hashlib, subprocess, urllib.request, concurrent.futures, datetime
CORE=[("ZipLime/security-master","3b922e657fe5140cf1de7a735a863276862d9c11"),
("ZipLime/insider-trading","56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f"),
("ZipLime/company-fundamentals","33eee0dea4d236454a3f726bb3e90f37249c5747"),
("ZipLime/institutional-portfolio-13f","ffac5124552d3b8bfe4ea2e88199f609dfd60483")]
BASE=os.path.expanduser("~/workspace/sigmafi-cross-sectional/warehouse/raw/ziplime")
def tree(ds,rev):
    with urllib.request.urlopen(f"https://huggingface.co/api/datasets/{ds}/tree/{rev}?recursive=true") as r:
        return json.load(r)
def dl(args):
    ds,rev,path,size=args
    dest=os.path.join(BASE,ds.split('/')[1],rev[:8],path)
    os.makedirs(os.path.dirname(dest),exist_ok=True)
    if os.path.exists(dest) and os.path.getsize(dest)==size:
        return {"dataset":ds,"path":path,"bytes":size,"status":"cached","revision":rev}
    url=f"https://huggingface.co/datasets/{ds}/resolve/{rev}/{path}"
    for _ in range(6):
        r=subprocess.run(["curl","-sL","--retry","3","-C","-","-o",dest+".part",url])
        if r.returncode==0 and (not size or os.path.getsize(dest+".part")==size): break
    else: raise RuntimeError(f"download failed {url}")
    os.rename(dest+".part",dest)
    return {"dataset":ds,"path":path,"bytes":os.path.getsize(dest),"status":"ok","revision":rev}
if __name__=="__main__":
    tasks=[]
    for ds,rev in CORE:
        tasks += [(ds,rev,e["path"],e.get("size",0)) for e in tree(ds,rev) if e["type"]=="file"]
    print("files",len(tasks),"bytes",sum(t[3] for t in tasks),flush=True)
    with concurrent.futures.ThreadPoolExecutor(32) as ex:
        manifest=list(ex.map(dl,tasks))
    for m in manifest:
        p=os.path.join(BASE,m["dataset"].split('/')[1],m["revision"][:8],m["path"])
        h=hashlib.sha256()
        with open(p,'rb') as f:
            for chunk in iter(lambda:f.read(1<<20),b''): h.update(chunk)
        m["sha256"]=h.hexdigest()
    out={"downloaded_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
         "license":"apache-2.0","files":manifest}
    with open(os.path.join(BASE,"manifest.json"),"w") as f: json.dump(out,f,indent=1)
    print("DONE",len(manifest),sum(m["bytes"] for m in manifest),flush=True)
