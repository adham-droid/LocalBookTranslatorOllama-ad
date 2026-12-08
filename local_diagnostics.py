"""Fork modification 2026-12-08; GPL-3.0. Read-only local readiness checks."""
import os
import platform
import shutil
import sys
from offline_policy import require_local_model

def installed_models(payload):
    if not isinstance(payload,dict) or not isinstance(payload.get("models"),list):
        raise ValueError("Invalid Ollama model inventory")
    items={}
    for entry in payload["models"]:
        if not isinstance(entry,dict):
            continue
        name=entry.get("name") or entry.get("model")
        try:
            require_local_model(name)
        except ValueError:
            continue
        size=entry.get("size")
        items[name]={"name":name,"size":size if type(size) is int and size>=0 else None}
    return sorted(items.values(),key=lambda x:x["name"].casefold())

def model_key(name):
    return name if ":" in name.rsplit("/",1)[-1] else name+":latest"

def model_readiness(models,configured,reachable=True):
    available={model_key(m["name"]) for m in models}
    return [{"role":role,"name":name,"installed":model_key(name) in available if reachable else None}
            for role,name in configured.items()]

def query_inventory():
    import requests
    try:
        with requests.Session() as session:
            session.trust_env=False
            with session.get("http://127.0.0.1:11434/api/tags",timeout=3,allow_redirects=False) as response:
                if response.status_code!=200:
                    raise ValueError("Ollama inventory unavailable")
                return {"reachable":True,"models":installed_models(response.json())}
    except (requests.RequestException,ValueError):
        return {"reachable":False,"models":[]}

def system_info(workspace):
    disk=shutil.disk_usage(workspace)
    ram=None
    if os.name=="nt":
        try:
            import ctypes
            class MemoryStatus(ctypes.Structure):
                _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong)]+[(field,ctypes.c_ulonglong) for field in ("total","available","page_total","page_available","virtual_total","virtual_available","extended")]
            status=MemoryStatus()
            status.length=ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                ram=status.total
        except (AttributeError,OSError):
            pass
    elif hasattr(os,"sysconf"):
        try:
            ram=os.sysconf("SC_PHYS_PAGES")*os.sysconf("SC_PAGE_SIZE")
        except (ValueError,OSError):
            pass
    return {"os":platform.system(),"python":platform.python_version(),"architecture":platform.machine(),
            "logical_cpus":os.cpu_count(),"ram_bytes":ram,"disk_free_bytes":disk.free,
            "python_supported":sys.version_info[:2] in {(3,10),(3,13)}}
