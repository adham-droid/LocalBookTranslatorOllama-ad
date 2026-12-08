"""Fork modification 2026-12-08; GPL-3.0. Local project catalog."""
import json
from datetime import datetime, timezone
from pathlib import Path
from local_settings import load_settings, save_settings, validate_settings
from workspace import workspace_root

def list_projects(base, active=""):
    base = Path(base)
    result = []
    def entry(root, project_id):
        try:
            settings = load_settings(root / "settings.local.json")
            error = False
        except (OSError, ValueError):
            settings = {}
            error = True
        inputs = root / "input"
        output = root / "output" / "structured"
        return {"id": project_id, "title": settings.get("book_title", project_id or "Legacy workspace"),
                "active": project_id == active, "settings_error": error,
                "source_language": settings.get("source_language", "English"),
                "target_language": settings.get("target_language", "Persian"),
                "input_files": sum(p.is_file() for p in inputs.iterdir()) if inputs.is_dir() else 0,
                "structured_pages": sum(p.is_file() for p in output.glob("page_*.json"))}
    result.append(entry(base, ""))
    projects = base / "projects"
    if projects.is_dir():
        for path in sorted(projects.iterdir()):
            if path.is_symlink() or not path.is_dir():
                continue
            try:
                root = workspace_root(base, path.name)
            except ValueError:
                continue
            result.append(entry(root, path.name))
    return result

def create_project(base, project_id, title, source="English", target="Persian"):
    if not isinstance(project_id, str) or not project_id:
        raise ValueError("A named project ID is required")
    root = workspace_root(base, project_id)
    values = validate_settings({"book_title": title, "source_language": source, "target_language": target})
    root.parent.mkdir(parents=True, exist_ok=True)
    root.mkdir(exist_ok=False)
    try:
        (root / "input").mkdir()
        (root / "output").mkdir()
        save_settings(root / "settings.local.json", values)
    except BaseException:
        # Keep a partial directory for inspection; never delete user content.
        raise
    return root
