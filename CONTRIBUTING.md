# Contributing

Thank you for considering a contribution to LocalBookTranslatorOllama.

## Ways to help

- Report reproducible bugs in OCR, translation, page ordering, PDF conversion or Markdown assembly.
- Improve Persian/English documentation.
- Test different Ollama OCR and translation models.
- Improve grounding prompts, bounding-box parsing and crop quality.
- Improve translation consistency, terminology handling and checkpoint recovery.
- Submit focused bug fixes or feature pull requests.

## Before opening an issue

Include:

- Operating system and Python version.
- Ollama version and exact model tags (`ollama list` output, if relevant).
- Which workflow you used: classic OCR/translation or structured extraction/Book Builder.
- Steps to reproduce the problem.
- Relevant log excerpt and a small, non-sensitive sample page when possible.
- Expected behavior and actual behavior.

Do not upload copyrighted books, private documents, API keys or personal data unless you have the right to share them. Redact secrets from logs and screenshots.

## Development setup

```bash
git clone https://github.com/salehmohaghegh-glitch/LocalBookTranslatorOllama.git
cd LocalBookTranslatorOllama
python -m venv .venv
```

Activate the environment, then install:

```bash
python -m pip install -r requirements-web.txt
```

Start Ollama and install the model tags needed for the workflow you are testing. Launch the application with:

```bash
python web/run.py
```

## Pull request expectations

- Keep changes focused and explain the user-visible effect.
- Preserve the separation between the classic flow and structured flow unless the PR intentionally changes that architecture.
- Update the relevant documentation when behavior, configuration, routes, output files or dependencies change.
- Do not commit local input books, generated output, model weights, API keys, virtual environments or Python cache files.
- Include manual test steps and the environment used.
- Do not claim a feature is supported unless it is implemented and tested.

## License

By contributing, you agree that your contribution is provided under the repository's GNU GPL v3 license, unless a different arrangement is explicitly agreed with the maintainers.
