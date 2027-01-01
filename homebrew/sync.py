#!/usr/bin/env python3
"""Build an explicit 5etools distribution catalog from the live authoritative files."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import time
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = "https://raw.githubusercontent.com/sefjoe/one-shots-5etools/refs/heads/main/"
def load(path):
    return json.loads(path.read_text(encoding="utf-8"))
def dump(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
def download(url):
    # Cache-bust raw branch URLs so a new canonical commit is not hidden by CDN cache.
    req = urllib.request.Request(url + ("&" if "?" in url else "?") + "catalog_sync=" + str(int(time.time())), headers={"User-Agent":"Offscreen Worlds homebrew catalog"})
    with urllib.request.urlopen(req, timeout=40) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status}: {url}")
        return response.read()
def strip_josric_notes(d):
    """Approved private companion is never distributed in the new catalog."""
    n = "Designer's Notes for Grayson"
    changed = False
    for adv in d["adventure"]:
        for c in adv["contents"]:
            if n in c.get("headers", []):
                c["headers"].remove(n)
                changed=True
    for ad in d["adventureData"]:
        for chapter in ad["data"]:
            entries = chapter.get("entries", [])
            filtered = [e for e in entries if not isinstance(e, dict) or e.get("name") != n]
            if len(filtered) != len(entries):
                chapter["entries"]=filtered
                changed=True
    return changed

def build():
    rows=load(HERE/"sources.json")
    assert len({r["source"] for r in rows}) == len(rows)
    files={}; timestamps={}; props={}; sources={}; meta={}; ids={}; provenance=[]
    for r in rows:
        path=r.get("local")
        url=r.get("url") or BASE+path
        data = (ROOT/path).read_bytes() if path and (ROOT/path).exists() else download(url)
        raw_hash=hashlib.sha256(data).hexdigest()
        d=json.loads(data)
        m=d["_meta"]; s=m["sources"]
        assert r["source"] in [x["json"] for x in s], (r["title"],s)
        assert d["adventure"] and d["adventureData"]
        assert {(x["source"],x["id"]) for x in d["adventure"]} == {(x["source"],x["id"]) for x in d["adventureData"]}
        assert len({x["id"] for x in d["adventure"]}) == len(d["adventure"])
        omitted=r.get("omit_private_designer_notes",False) and strip_josric_notes(d)
        if omitted:
            # Keep all gameplay untouched; only the explicitly private heading and section are removed.
            data=dump(d)
        name=f'{r["author"]}; {r["title"]}.json'
        rel="adventure/"+name
        assert rel not in files
        files[rel]=data
        t={k:v for k,v in [("a",m.get("dateAdded")),("m",m.get("dateLastModified"))] if v is not None}
        published=[dt.datetime.fromisoformat(x["dateReleased"].replace("Z","+00:00")) for x in s if x.get("dateReleased")]
        if published:
            latest=max(v.replace(tzinfo=dt.timezone.utc) if v.tzinfo is None else v for v in published)
            t["p"]=int(latest.timestamp())
        timestamps[rel]=t
        for k in list(d)+list(m.get("includes",{})):
            if not k.startswith("_") and k!="$schema": props.setdefault(k,{})[rel]="adventure"
        for x in s:
            assert x["json"] not in sources,x["json"]
            sources[x["json"]]=rel
        md={"n":[x["full"] for x in s if x.get("full")],"a":[x["abbreviation"] for x in s if x.get("abbreviation")],"e":{"classic":0,"one":1}.get(m.get("edition"),-1)}
        if m.get("status") and m["status"]!="ready": md["s"]=m["status"]
        if m.get("ai"):md["ai"]=1
        if any(x.get("partnered") for x in s):md["p"]=1
        meta[name]=md
        for k in ("adventure","book"):
            for x in d.get(k,[]):
                if x.get("id") and x.get("source") and x.get("name"):
                    key=x["id"].lower()
                    assert key not in ids,key
                    ids[key]={k:x[k] for k in ("name","source","id")}
        provenance.append({"title":r["title"],"source":r["source"],"version":s[0].get("version"),"canonical_url":url,"canonical_sha256":raw_hash,"catalog_sha256":hashlib.sha256(data).hexdigest(),"private_notes_omitted":bool(omitted)})
    files.update({f"_generated/{name}.json":dump(obj) for name,obj in [("index-timestamps",timestamps),("index-props",props),("index-sources",sources),("index-meta",meta),("index-adventure-book-ids",ids)]})
    files["manifest.json"]=dump(provenance)
    # Verify every path before publishing; only fully built sets replace output.
    assert set(props["adventure"]) == set(sources.values()) == set(timestamps)
    for rel,data in files.items():
        dest=HERE/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists() or dest.read_bytes()!=data:dest.write_bytes(data)
    print(f"Catalog verified: {len(rows)} sources; {len(ids)} adventure/book IDs; {len(files)} generated files")
if __name__=="__main__":build()
