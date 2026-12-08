"""Fork modification 2026-12-08; GPL-3.0. Maintainer-only network audit; never executes wheels."""
import argparse
import json
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError
try:
    from .inspect_wheels import inspect
    from .offline_lock import canonical
except ImportError:
    from inspect_wheels import inspect
    from offline_lock import canonical

def request_json(url, payload=None):
    data=None if payload is None else json.dumps(payload).encode("utf-8")
    request=Request(url,data=data,headers={"Accept":"application/json","Content-Type":"application/json","User-Agent":"LocalBookTranslator-maintainer-audit/1"})
    with urlopen(request,timeout=25) as response:
        raw=response.read(16*1024*1024+1)
        if len(raw)>16*1024*1024:
            raise ValueError("Audit response too large")
        return json.loads(raw)

def upstream_status(item, release):
    matches=[f for f in release["urls"] if f.get("filename")==item["filename"]]
    if not matches:
        return "file_not_found"
    if not any(f.get("digests",{}).get("sha256")==item["sha256"] for f in matches):
        return "hash_mismatch"
    return "yanked" if all(f.get("yanked",False) for f in matches if f.get("digests",{}).get("sha256")==item["sha256"]) else "matched"

def osv_ids(name, version, request=request_json):
    ids=set()
    token=None
    seen=set()
    while True:
        query={"package":{"name":name,"ecosystem":"PyPI"},"version":version}
        if token:
            query["page_token"]=token
        response=request("https://api.osv.dev/v1/query",query)
        if not isinstance(response,dict):
            raise ValueError("Invalid OSV response")
        for entry in response.get("vulns",[]):
            if not entry.get("withdrawn"):
                ids.add(entry["id"])
        token=response.get("next_page_token")
        if not token:
            return sorted(ids)
        if token in seen or len(seen)>=100:
            raise ValueError("Unexpected OSV pagination")
        seen.add(token)

def candidate_inventory(root):
    root=root.resolve()
    result=[]
    for path in sorted(root.rglob("*.whl")):
        if not path.resolve().is_relative_to(root):
            raise ValueError("Wheel outside repository")
        item=inspect(path)
        item["path"]=path.relative_to(root).as_posix()
        item["filename"]=path.name
        item["name"]=canonical(item["name"])
        if not isinstance(item["version"],str) or not re.fullmatch(r"[A-Za-z0-9.!+_-]+",item["version"]):
            raise ValueError("Invalid wheel version")
        result.append(item)
    if not result:
        raise ValueError("No wheel candidates")
    return result

def audit(items, request=request_json):
    releases={}
    vulnerabilities={}
    for item in items:
        key=(item["name"],item["version"])
        if key not in releases:
            try:
                releases[key]=request("https://pypi.org/pypi/"+quote(key[0],safe="")+"/"+quote(key[1],safe="")+"/json")
            except HTTPError as exc:
                releases[key]={"audit_error":"release_not_found" if exc.code==404 else "http_"+str(exc.code)}
            except Exception:
                releases[key]={"audit_error":"lookup_failed"}
        release=releases[key]
        try:
            item["provenance"]=release["audit_error"] if "audit_error" in release else upstream_status(item,release)
        except (ValueError,TypeError,KeyError):
            item["provenance"]="invalid_response"
        if key not in vulnerabilities:
            try:
                vulnerabilities[key]={"status":"checked","ids":osv_ids(*key,request=request)}
            except Exception:
                vulnerabilities[key]={"status":"lookup_failed","ids":[]}
        item["advisories"]=vulnerabilities[key]
    return items

def candidate_sbom(items, timestamp):
    components=[]
    for item in items:
        name,version=item["name"],item["version"]
        properties=[{"name":"booktranslator:wheel:path","value":item["path"]},
                    {"name":"booktranslator:pypi:status","value":item["provenance"]}]
        for key in ("license","license_expression"):
            if item.get(key):
                properties.append({"name":"booktranslator:declared:"+key,"value":str(item[key])})
        components.append({"type":"library","bom-ref":item["path"],"name":name,"version":version,
                           "purl":"pkg:pypi/"+quote(name,safe="")+"@"+quote(version,safe=""),
                           "hashes":[{"alg":"SHA-256","content":item["sha256"]}],"properties":properties})
    return {"bomFormat":"CycloneDX","specVersion":"1.5","serialNumber":"urn:uuid:"+str(uuid.uuid4()),
            "version":1,"metadata":{"timestamp":timestamp,"properties":[{"name":"booktranslator:scope","value":"bundled wheel candidates only; not resolved runtime SBOM"}]},"components":components}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    timestamp=datetime.now(timezone.utc).isoformat()
    items=audit(candidate_inventory(args.root))
    issues=[item for item in items if item["provenance"]!="matched" or
            item["advisories"]["status"]!="checked" or item["advisories"]["ids"]]
    report={"timestamp":timestamp,"scope":"all bundled wheel candidates","wheel_count":len(items),
            "issues":len(issues),"wheels":items}
    (args.output/"supply-chain.json").write_text(json.dumps(report,indent=2,ensure_ascii=True),encoding="utf-8")
    (args.output/"wheel-candidates.cdx.json").write_text(json.dumps(candidate_sbom(items,timestamp),indent=2),encoding="utf-8")
    print(f"Audited {len(items)} wheels; {len(issues)} require review")
    for item in issues:
        print(item["path"],item["provenance"],item["advisories"]["status"],",".join(item["advisories"]["ids"]))
    return int(bool(issues))

if __name__=="__main__":
    sys.exit(main())
