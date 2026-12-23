# Search
<!-- agent-hint
covers: search_wikihow, WikiHow.search, unread pages
source: pywikihow/__init__.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: requests.md
-->

A search reads one result page of the site and then each article of it. Results that are not articles are left out.

```py
import pywikihow

results = pywikihow.search_wikihow("how to learn programming", max_results=3)
for how_to in results:
    print(how_to.title)
for url, error in results.failed.items():
    print(url, error)

for how_to in pywikihow.WikiHow.search("how to learn python"):
    how_to.print()
```

| Call | Result | Default of `max_results` |
| :--- | :--- | :--- |
| `search_wikihow(query, max_results=10, lang="en")` | A list, `SearchResults`, with `failed` | 10 |
| `WikiHow.search(search_term, max_results=-1, lang="en")` | A generator | all of the result page |

## Unread pages

An article that cannot be read does not stop the search. The package logs a warning and goes on.

- `search_wikihow` maps the address of each unread page to its error in `failed`. It raises `ParseError` only when there is no hit and a page failed.
- `WikiHow.search` raises `ParseError` after the last hit, when a page failed and `max_results` was not reached. Without `max_results`, each failed page has this effect, so put the loop in a `try` block.

An empty list without an error means that nothing matches. A failed search page raises a `requests` exception. A result page that the package does not know raises `ParseError`.

---
[← Prev](articles.md) · [Home](index.md) · [Next →](requests.md)
