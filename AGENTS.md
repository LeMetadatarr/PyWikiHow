# AGENTS.md

PyWikiHow is an unofficial Python client for wikiHow.

| Path | Content |
| :--- | :--- |
| `pywikihow/__init__.py` | Articles, search and requests |
| `tests/` | Tests |

Setup and tests:

```bash
uv venv
uv pip install --prerelease=allow -e ".[test]"
.venv/bin/pytest
```

Rules:

- Documentation examples send no request to wikiHow.
- Never edit `pywikihow/version.py`.
