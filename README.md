# PyWikiHow
<!-- agent-hint
covers: what the package does, install, one example, links
source: pywikihow/__init__.py, pyproject.toml
generated: no
verify: python ../.github/scripts/check_examples.py
see: docs/index.md
-->

PyWikiHow is an unofficial Python client for wikiHow. It reads an article into a title, an introduction and a list of steps. It also searches and gets a random article.

## Install

Python 3.11 or later.

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow pywikihow
```

## Example

This example sends nothing to wikiHow. A session of its own gives a made-up article.

```python
import requests
import pywikihow

PAGE = """<h1 class="title_lg"><a href="https://www.wikihow.com/Water-a-Plant">How to Water a Plant</a></h1>
<div class="mf-section-0">A made-up introduction.</div>
<div class="section steps sticky"><span class="mw-headline">Steps</span>
<div class="step"><b>Check the soil.</b> It must be dry.</div>
<div class="step"><b>Pour water.</b> Stop when it drains.</div></div>"""


class MadeUpSite(requests.Session):
    def get(self, url, **kwargs):
        reply = requests.Response()
        reply.status_code, reply.url, reply.encoding = 200, url, "utf-8"
        reply._content = PAGE.encode()
        return reply


pywikihow.session = MadeUpSite()

how_to = pywikihow.HowTo("https://www.wikihow.com/Water-a-Plant")
print(how_to.title)
for step in how_to.steps:
    print(step.number, step.summary)
```

```text
Water a Plant
1 Check the soil.
2 Pour water.
```

## Documentation

| Page | Content |
| :--- | :--- |
| [Index](docs/index.md) | The reading order |
| [Articles](docs/articles.md) | Articles, steps, languages |
| [Search](docs/search.md) | Search results and unread pages |
| [Requests and errors](docs/requests.md) | Time limit, cache, errors |

## Terms

You are responsible for the terms of the site.

## Licence

MIT, see [LICENSE.md](LICENSE.md).
