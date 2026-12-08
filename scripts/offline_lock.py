"""Fork modification 2026-12-08; GPL-3.0. Local wheel audit and hash lock."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname
try:
    from .inspect_wheels import inspect
except ImportError:
    from inspect_wheels import inspect

def canonical(name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*",name):
        raise ValueError("Invalid package name")
    return re.sub(r"[-_.]+","-",name).lower()

def inventory(folder):
    root=Path(folder).resolve()
    entries=[]
    for path in sorted(root.glob("*.whl")):
        if path.resolve().parent!=root:
            raise ValueError("Wheel outside inventory directory")
        item=inspect(path)
        if any("@" in requirement for requirement in item["requires_dist"]):
            raise ValueError("Direct-reference dependency in "+path.name)
        item["path"]=path.name
        canonical(item["name"])
        entries.append(item)
    if not entries:
        raise ValueError("No wheel files")
    return entries

def lock_resolution(report,folder,entries):
    root=Path(folder).resolve()
    by_file={item["path"]:item for item in entries}
    resolved={}
    for entry in report["install"]:
        url=urlsplit(entry["download_info"]["url"])
        if url.scheme!="file" or url.netloc not in ("","localhost") or url.query or url.fragment:
            raise ValueError("Non-local resolution")
        path=Path(url2pathname(url.path)).resolve()
        if path.parent!=root or path.name not in by_file:
            raise ValueError("Resolution outside audited wheel folder")
        item=by_file[path.name]
        meta=entry["metadata"]
        name=canonical(meta["name"])
        version=meta["version"]
        if name!=canonical(item["name"]) or version!=item["version"]:
            raise ValueError("Wheel metadata mismatch")
        if not isinstance(version,str) or not re.fullmatch(r"[A-Za-z0-9.!+_-]+",version):
            raise ValueError("Invalid package version")
        digest=inspect(path)["sha256"]
        if digest!=item["sha256"]:
            raise ValueError("Wheel changed after inventory")
        reported=entry["download_info"].get("archive_info",{}).get("hashes",{}).get("sha256")
        if reported and reported!=digest:
            raise ValueError("Resolver hash mismatch")
        if name in resolved:
            raise ValueError("Duplicate resolved package")
        resolved[name]={"name":name,"version":version,"sha256":digest,"wheel":path.name}
    if not resolved:
        raise ValueError("Empty resolution")
    return [resolved[name] for name in sorted(resolved)]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--report",type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    if args.report is None:
        entries=inventory(args.folder)
        (args.output/"wheel-inventory.json").write_text(json.dumps(entries,ensure_ascii=True,indent=2),encoding="utf-8")
    else:
        entries=json.loads((args.output/"wheel-inventory.json").read_text(encoding="utf-8"))
        report=json.loads(args.report.read_text(encoding="utf-8"))
        resolved=lock_resolution(report,args.folder,entries)
        (args.output/"resolved-wheels.json").write_text(json.dumps(resolved,indent=2),encoding="utf-8")
        (args.output/"requirements.lock.txt").write_text("".join(
            f'{item["name"]}=={item["version"]} --hash=sha256:{item["sha256"]}\n' for item in resolved),encoding="utf-8")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
