"""Fork modification 2026-12-08; GPL-3.0. Prepare once online, install offline."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from offline_lock import canonical, inventory, lock_resolution

ROOT=Path(__file__).resolve().parent.parent
PINS=ROOT/"requirements-preview-py313.txt"
WHEELS=ROOT/"preview-wheels"
AUDIT=ROOT/"preview-audit"
VENV=ROOT/".preview-venv"
PIP=["-m","pip","--isolated","--disable-pip-version-check","--no-cache-dir"]

def run(*args):
    subprocess.run([str(x) for x in args],cwd=ROOT,check=True)

def target():
    import platform
    if sys.platform!="win32" or sys.version_info[:2]!=(3,13) or platform.machine().lower() not in ("amd64","x86_64") or sys.maxsize<=2**32:
        raise ValueError("Windows x64 and Python 3.13 are required")

def expected_versions():
    result={}
    for line in PINS.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        name,version=line.split("==")
        result[canonical(name.split("[")[0])]=version
    return result

def validate(wheels,audit):
    items=json.loads((audit/"resolved-wheels.json").read_text(encoding="utf-8"))
    report=json.loads((audit/"supply-chain.json").read_text(encoding="utf-8"))
    if report["issues"]!=0 or not items:
        raise ValueError("Successful audit required")
    evidence={(x["filename"],x["sha256"]) for x in report["wheels"] if
              x["provenance"]=="matched" and x["advisories"]=={"status":"checked","ids":[]}}
    actual={x["path"]:x for x in inventory(wheels)}
    versions={}
    lines=[]
    filenames=set()
    for item in items:
        name=canonical(item["name"])
        version=item["version"]
        filename=item["wheel"]
        sha=item["sha256"]
        if name in versions or filename in filenames or not re.fullmatch(r"[a-z0-9.!+_-]+",version,re.I):
            raise ValueError("Invalid selected package")
        entry=actual.get(filename)
        if not entry or canonical(entry["name"])!=name or entry["version"]!=version or entry["sha256"]!=sha or (filename,sha) not in evidence:
            raise ValueError("Wheel does not match verified evidence: "+filename)
        versions[name]=version
        filenames.add(filename)
        lines.append(f"{name}=={version} --hash=sha256:{sha}\n")
    if versions!=expected_versions() or filenames!=set(actual):
        raise ValueError("Unexpected or missing preview package")
    return "".join(sorted(lines))

def prepare():
    target()
    if WHEELS.exists() or AUDIT.exists():
        raise ValueError("Use a fresh source folder or archive old preview-wheels and preview-audit first")
    WHEELS.mkdir()
    AUDIT.mkdir()
    run(sys.executable,*PIP,"download","--index-url","https://pypi.org/simple","--only-binary=:all:","--dest",WHEELS,"-r",PINS)
    run(sys.executable,ROOT/"scripts/audit_supply_chain.py",WHEELS,AUDIT)
    run(sys.executable,*PIP,"install","--no-index","--only-binary=:all:","--find-links",WHEELS,"--ignore-installed","--dry-run","--report",AUDIT/"resolution.json","-r",PINS)
    resolved=lock_resolution(json.loads((AUDIT/"resolution.json").read_text(encoding="utf-8")),WHEELS,inventory(WHEELS))
    (AUDIT/"resolved-wheels.json").write_text(json.dumps(resolved,indent=2),encoding="utf-8")
    (AUDIT/"requirements.lock.txt").write_text(validate(WHEELS,AUDIT),encoding="utf-8")
    run(sys.executable,ROOT/"scripts/collect_license_evidence.py",WHEELS,AUDIT)
    print("Preparation complete. Transfer this source folder and preview-wheels / preview-audit to the offline machine.")

def install(wheels,audit):
    target()
    lock=validate(wheels,audit)
    lock_path=audit/"requirements.lock.txt"
    if lock_path.read_text(encoding="utf-8")!=lock:
        raise ValueError("Hash lock mismatch")
    if VENV.exists():
        raise ValueError("Preview environment already exists. Archive .preview-venv before a clean installation.")
    run(sys.executable,"-m","venv",VENV)
    python=VENV/"Scripts/python.exe"
    run(python,*PIP,"install","--no-index","--only-binary=:all:","--find-links",wheels,"--require-hashes","-r",lock_path)
    run(python,*PIP,"check")
    run(python,"-c","from web.app import app; assert app.title")
    (VENV/"preview-ready.json").write_text(json.dumps({"version":"3.0.0-beta.1","pins_sha256":hashlib.sha256(PINS.read_bytes()).hexdigest()}),encoding="utf-8")
    print("Preview installed. Run start_preview.bat.")

def launch(args):
    target()
    python=VENV/"Scripts/python.exe"
    marker=json.loads((VENV/"preview-ready.json").read_text(encoding="utf-8"))
    if marker.get("pins_sha256")!=hashlib.sha256(PINS.read_bytes()).hexdigest() or not python.is_file():
        raise ValueError("Preview installation needs verification")
    # Always disable cloud in the preview launcher.
    os.environ["BOOK_TRANSLATOR_ENABLE_CLOUD"]="0"
    os.environ["BOOK_TRANSLATOR_PREVIEW"]="1"
    os.environ["OLLAMA_NO_CLOUD"]="1"
    run(python,ROOT/"web/run.py",*args)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("prepare")
    p=sub.add_parser("install")
    p.add_argument("--wheels",type=Path,default=WHEELS)
    p.add_argument("--audit",type=Path,default=AUDIT)
    p=sub.add_parser("launch")
    p.add_argument("args",nargs=argparse.REMAINDER)
    args=parser.parse_args()
    if args.action=="prepare": prepare()
    elif args.action=="install": install(args.wheels.resolve(),args.audit.resolve())
    else: launch(args.args)
if __name__=="__main__":
    main()
