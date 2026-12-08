"""Fork modification 2026-12-08; GPL-3.0. Collect declared notices from audited selected wheels."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
try:
    from .inspect_wheels import inspect
    from .offline_lock import canonical
except ImportError:
    from inspect_wheels import inspect
    from offline_lock import canonical

MAX_NOTICE=4*1024*1024
MAX_TOTAL=64*1024*1024

def collect(folder, resolved, audited, output):
    root=Path(folder).resolve()
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    by_name={item["filename"]:item for item in audited["wheels"]}
    rows=[]
    total=0
    if not resolved or audited["issues"]!=0:
        raise ValueError("Selected wheels require a successful audit")
    for item in resolved:
        name=canonical(item["name"])
        filename=item["wheel"]
        if Path(filename).name!=filename or not filename.endswith(".whl"):
            raise ValueError("Invalid wheel filename")
        path=(root/filename).resolve()
        if path.parent!=root:
            raise ValueError("Wheel outside candidate directory")
        evidence=by_name.get(filename)
        if not evidence or evidence["provenance"]!="matched" or evidence["advisories"]!={"status":"checked","ids":[]}:
            raise ValueError("Wheel not cleared by the recorded automated audit")
        metadata=inspect(path)
        if (metadata["sha256"]!=item["sha256"] or metadata["sha256"]!=evidence["sha256"]
            or canonical(metadata["name"])!=name or metadata["version"]!=item["version"]):
            raise ValueError("Selected wheel metadata/hash mismatch")
        package_dir=output/name
        package_dir.mkdir(exist_ok=True)
        files=[]
        with ZipFile(path) as archive:
            for info in archive.infolist():
                if info.is_dir():
                    continue
                leaf=PurePosixPath(info.filename).name.casefold()
                if not (leaf.startswith(("license","licence","copying","copyright","notice","authors")) or
                        ".dist-info/licenses/" in info.filename.casefold()):
                    continue
                total+=info.file_size
                if info.file_size>MAX_NOTICE or total>MAX_TOTAL:
                    raise ValueError("Notice exceeds evidence limit")
                data=archive.read(info)
                # Never extract an archive-controlled filesystem path.
                destination=package_dir/f"notice-{len(files)+1:03d}.txt"
                destination.write_bytes(data)
                files.append({"archive_path":info.filename,"evidence_path":destination.relative_to(output).as_posix(),
                              "sha256":hashlib.sha256(data).hexdigest()})
        rows.append({"name":name,"version":item["version"],"wheel":filename,"sha256":item["sha256"],
                     "license":metadata["license"],"license_expression":metadata["license_expression"],
                     "license_classifiers":metadata["license_classifiers"],"notice_files":files,
                     "review":"manual_required","missing_notice_files":not bool(files)})
    return rows

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("audit",type=Path)
    args=parser.parse_args()
    resolved=json.loads((args.audit/"resolved-wheels.json").read_text(encoding="utf-8"))
    audited=json.loads((args.audit/"supply-chain.json").read_text(encoding="utf-8"))
    rows=collect(args.folder,resolved,audited,args.audit/"license-evidence")
    (args.audit/"license-review.json").write_text(json.dumps(rows,ensure_ascii=True,indent=2),encoding="utf-8")
    print(f"Collected license evidence for {len(rows)} selected wheels; manual review required for all.")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
