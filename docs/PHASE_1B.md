# Phase 1B — local workspace and recovery

2026-12-08. Use the existing launch command without any environment change to retain the legacy input/output and settings. For a separate book in Windows PowerShell:

    $env:BOOK_TRANSLATOR_WORKSPACE = "book-a"
    python web/run.py

Stop the server before switching to another workspace. To return to the original workspace:

    Remove-Item Env:BOOK_TRANSLATOR_WORKSPACE
    python web/run.py

Each named workspace uses projects/<id>/input, output and settings.local.json. No automatic migration or deletion of existing books. CLI and web startup read the same environment. Do not run multiple processes against the same workspace. Workspace selection GUI and multi-process locks are future work.

Web OCR now stages a full run before publishing; earlier output is retained under output/history. On ordinary publication failures the function attempts rollback. This is not a crash-proof filesystem transaction; keep backups. Translation checkpoints include source and configuration identity; old unversioned checkpoints restart. This is structured flow only; classic CLI checkpoint behavior and OCR text/structured editing synchronization remain open.

Run python -m unittest discover -s tests -v. No runtime model test or Windows smoke test performed. Do not distribute new installers pending compliance gates.
