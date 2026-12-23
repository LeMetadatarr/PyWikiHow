# Requests and errors
<!-- agent-hint
covers: timeout, cache, errors, own session
source: pywikihow/__init__.py, pywikihow/exceptions.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: search.md
-->

## Errors

A failed request raises a `requests` exception. A page that is not the expected page raises `pywikihow.exceptions.ParseError`, a `RuntimeError`.

## Time limit

A request waits 30 seconds for a reply. Assign another value to `pywikihow.timeout`.

## Cache

The package keeps each successful reply in memory for one hour, so a second read of the same address sends no request. The random article page is not kept: each `RandomHowTo()` asks for a new article. To turn the cache off, assign `pywikihow.session = requests.Session()`.

## Your own session

`pywikihow.session` is the session of all requests. Set `pywikihow.session.proxies` for a proxy. Assign a `requests.Session` to it to answer from saved pages, as in the [README](../README.md) example. A plain session has no cache.

---
[← Prev](search.md) · [Home](index.md)
