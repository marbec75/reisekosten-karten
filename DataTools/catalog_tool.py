#!/usr/bin/env python3
"""Public OSM data catalog. Does not read any iPhone data or app source."""
import argparse, hashlib, json, pathlib, re, sqlite3, urllib.parse
REGIONS=set("BW BY BE BB HB HH HE MV NI NW RP SL SN ST SH TH".split())
MAX=2_000_000_000
def load_manifest(p):
    data=json.loads(p.read_text(encoding="utf-8"))
    if data.get("schema")!="reisekosten.maps.v1" or not isinstance(data.get("packages"),list):raise ValueError("Invalid catalog schema")
    return data["packages"]
def validate(p):
    assert set(p)=={"region","source","date","sizeBytes","sha256","downloadURL"}
    assert p["region"] in REGIONS and p["source"]=="OSM"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}",p["date"])
    assert isinstance(p["sizeBytes"],int) and 0<p["sizeBytes"]<=MAX
    assert re.fullmatch(r"[a-f0-9]{64}",p["sha256"])
    u=urllib.parse.urlparse(p["downloadURL"])
    assert u.scheme=="https" and u.hostname and not u.username and not u.password and not u.fragment and u.path.endswith(".sqlite")
    return p
def atomic_json(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(path)
def entry(db,repo,tag):
    assert re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repo)
    assert re.fullmatch(r"[A-Za-z0-9_.-]+",tag)
    with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as conn:
        m=conn.execute("select region,source,date from meta").fetchone()
        assert m and db.name==m[0]+"_OSM.sqlite"
        assert conn.execute("pragma quick_check(1)").fetchone()[0]=="ok"
    size=db.stat().st_size
    if not 0<size<=MAX:raise ValueError("Package exceeds supported 2 GB limit")
    with db.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    return validate(dict(region=m[0],source=m[1],date=m[2],sizeBytes=size,sha256=digest,downloadURL=f"https://github.com/{repo}/releases/download/{tag}/{db.name}"))
def merge(path,newdir):
    previous=load_manifest(path) if path.exists() else []
    by_id={}
    for p in previous:
        p=validate(p)
        if p["region"] in by_id:raise ValueError("Duplicate catalog region")
        by_id[p["region"]]=p
    incoming=set()
    for f in sorted(newdir.glob("*.json")):
        p=validate(json.loads(f.read_text(encoding="utf-8")))
        if p["region"] in incoming:raise ValueError("Duplicate new region")
        incoming.add(p["region"]);by_id[p["region"]]=p
    if not incoming:raise ValueError("No newly published assets")
    atomic_json(path,dict(schema="reisekosten.maps.v1",packages=[by_id[r] for r in sorted(by_id)]))
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    subs=parser.add_subparsers(dest="cmd",required=True)
    a=subs.add_parser("entry");a.add_argument("db",type=pathlib.Path);a.add_argument("repo");a.add_argument("tag");a.add_argument("out",type=pathlib.Path)
    b=subs.add_parser("merge");b.add_argument("catalog",type=pathlib.Path);b.add_argument("entries",type=pathlib.Path)
    args=parser.parse_args()
    if args.cmd=="entry":atomic_json(args.out,entry(args.db,args.repo,args.tag))
    else:merge(args.catalog,args.entries)
