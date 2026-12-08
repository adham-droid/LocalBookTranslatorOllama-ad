"""Fork modification 2026-12-08; GPL-3.0. Web launcher with workspace selection."""
import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

def choose_workspace(base):
    import tkinter as tk
    from tkinter import ttk
    from project_library import list_projects
    projects = list_projects(base)
    root = tk.Tk()
    root.title("Book Translator — Select project")
    root.geometry("480x300")
    ttk.Label(root, text="Select a book workspace").pack(pady=12)
    box = tk.Listbox(root, exportselection=False)
    box.pack(fill="both", expand=True, padx=15, pady=5)
    for project in projects:
        box.insert("end", project["title"] + " [" + (project["id"] or "default") + "]")
    box.selection_set(0)
    selected = []
    def open_project():
        if box.curselection():
            selected.append(projects[box.curselection()[0]]["id"])
            root.destroy()
    ttk.Button(root, text="Open project", command=open_project).pack(pady=12)
    box.bind("<Double-Button-1>", lambda event: open_project())
    root.mainloop()
    return selected[0] if selected else None

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--workspace", help="Named workspace ID; empty string selects legacy data")
    group.add_argument("--choose", action="store_true", help="Open graphical project selector")
    args = parser.parse_args()
    from workspace import workspace_root
    if args.choose:
        try:
            selected = choose_workspace(HERE.parent)
        except Exception as exc:
            parser.error("Graphical selector unavailable: " + str(exc))
        if selected is None:
            raise SystemExit(0)
        os.environ["BOOK_TRANSLATOR_WORKSPACE"] = selected
    elif args.workspace is not None:
        os.environ["BOOK_TRANSLATOR_WORKSPACE"] = args.workspace
    workspace_root(HERE.parent, os.environ.get("BOOK_TRANSLATOR_WORKSPACE", ""))
    import uvicorn
    print("Book Translator AI — http://127.0.0.1:8000")
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False, log_level="info")
