import io
import os
import re

import pytest
import requests
import urllib3

import pywikihow
from pywikihow import HowTo, RandomHowTo, search_wikihow
from pywikihow.exceptions import ParseError, UnsupportedLanguage

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def _fixture(name):
    with open(os.path.join(FIXTURES, name), "rb") as f:
        return f.read()


TIE_A_TIE = _fixture("tie_a_tie.html")
FOLD_FITTED_SHEET = _fixture("fold_fitted_sheet.html")
CONTAR_CELULAS_PT = _fixture("contar_celulas_pt.html")
SEARCH_BITCOIN = _fixture("search_bitcoin.html")
NOT_FOUND = _fixture("not_found.html")


def _patch_get_html(monkeypatch, mapping):
    """mapping: dict of substring -> fixture bytes, checked in order."""

    def fake_get_html(url):
        for substring, body in mapping.items():
            if substring in url:
                return body
        raise AssertionError(f"unexpected URL fetched in test: {url}")

    monkeypatch.setattr(pywikihow, "get_html", fake_get_html)


class TestHowToHappyPath:
    def test_parses_title_url_intro_and_steps(self, monkeypatch):
        _patch_get_html(monkeypatch, {"Tie-a-Tie": TIE_A_TIE})
        how = HowTo("https://www.wikihow.com/Tie-a-Tie", lazy=False)

        assert how.title == "Tie a Tie"
        assert how.url == "https://www.wikihow.com/Tie-a-Tie"
        assert how.intro
        assert how.n_steps == 36
        assert how.steps[0].summary == "Drape the tie around your neck."

    def test_as_dict_roundtrip(self, monkeypatch):
        _patch_get_html(monkeypatch, {"Tie-a-Tie": TIE_A_TIE})
        how = HowTo("https://www.wikihow.com/Tie-a-Tie", lazy=False)
        d = how.as_dict()

        assert d["title"] == how.title
        assert d["n_steps"] == how.n_steps
        assert len(d["steps"]) == how.n_steps
        assert d["steps"][0]["summary"] == how.steps[0].summary

    def test_lazy_parsing_defers_until_first_access(self, monkeypatch):
        _patch_get_html(monkeypatch, {"Tie-a-Tie": TIE_A_TIE})
        how = HowTo("https://www.wikihow.com/Tie-a-Tie")
        assert how._parsed is False
        assert how.title == "Tie a Tie"
        assert how._parsed is True


class TestPictureBug:
    """Regression tests for the step-picture correlation bug.

    wikiHow no longer nests step images inside their `div.step`, and no
    longer uses a `data-src` attribute for the final image URL. The old
    code assumed both, so `HowToStep.picture` was always empty and, on
    pages with more images than steps, `_parse_pictures` could raise an
    uncaught IndexError (masked as a generic ParseError).
    """

    def test_pictures_are_populated_from_src(self, monkeypatch):
        _patch_get_html(monkeypatch, {"Tie-a-Tie": TIE_A_TIE})
        how = HowTo("https://www.wikihow.com/Tie-a-Tie", lazy=False)

        pictured = [s for s in how.steps if s.picture]
        assert pictured, "no step picture was populated"
        for step in pictured:
            assert step.picture.startswith("http")

    def test_pictures_correlate_to_the_right_step(self, monkeypatch):
        _patch_get_html(monkeypatch, {"Tie-a-Tie": TIE_A_TIE})
        how = HowTo("https://www.wikihow.com/Tie-a-Tie", lazy=False)

        # Step-1 image must land on the first step (index 0), not on
        # whichever step happens to be next in image-list order.
        step_1_pic = how.steps[0].picture
        assert step_1_pic is not None
        assert "Step-1-" in step_1_pic

    def test_multi_part_page_does_not_raise_index_error(self, monkeypatch):
        # This page has more <a class="image"> links (12, including the
        # summary image) than the article's step count, and images are
        # spread unevenly across three "parts"/sections. Before the fix
        # this raised IndexError -> masked as ParseError.
        _patch_get_html(
            monkeypatch, {"Fold-a-Fitted-Sheet": FOLD_FITTED_SHEET}
        )
        how = HowTo("https://www.wikihow.com/Fold-a-Fitted-Sheet", lazy=False)

        assert how.n_steps == 11
        # first step of the article has a picture, correctly assigned
        assert how.steps[0].picture is not None
        assert "Step-1-" in how.steps[0].picture
        # the summary/intro image (no "Step-N" token) must never bleed
        # into a step's picture
        assert all(
            step.picture is None or "Summary" not in step.picture
            for step in how.steps
        )


class TestTitleUnicodeBug:
    """Regression test: non-ASCII titles must be percent-decoded."""

    def test_title_is_url_decoded(self, monkeypatch):
        _patch_get_html(
            monkeypatch, {"Contar-C%C3%A9lulas": CONTAR_CELULAS_PT}
        )
        how = HowTo(
            "https://pt.wikihow.com/Contar-C%C3%A9lulas-no-Google-"
            "Planilhas-no-Windows-ou-Mac",
            lazy=False,
        )
        assert "%" not in how.title
        assert "Células" in how.title


class TestSearch:
    def test_search_yields_howto_objects(self, monkeypatch):
        _patch_get_html(
            monkeypatch,
            {
                "wikiHowTo?search": SEARCH_BITCOIN,
                "wikihow.com/": TIE_A_TIE,
            },
        )
        # every result link resolves through the same stand-in fixture;
        # this exercises pagination/max_results, not per-result content
        monkeypatch.setattr(
            HowTo,
            "_parse",
            lambda self, html=None: setattr(self, "_parsed", True) or setattr(
                self, "_title", "stub"
            ),
        )
        results = search_wikihow("buy bitcoin", max_results=3)
        assert len(results) == 3

    def test_search_url_encodes_special_characters(self, monkeypatch):
        captured = {}

        def fake_get_html(url):
            captured.setdefault("url", url)
            return SEARCH_BITCOIN if "search=" in url else TIE_A_TIE

        monkeypatch.setattr(pywikihow, "get_html", fake_get_html)
        monkeypatch.setattr(
            HowTo,
            "_parse",
            lambda self, html=None: setattr(self, "_parsed", True) or setattr(
                self, "_title", "stub"
            ),
        )
        search_wikihow("buy bitcoin & stocks", max_results=1)
        assert "&" not in captured["url"].split("search=", 1)[1]
        assert "%26" in captured["url"] or "+" not in captured["url"]

    def test_unsupported_language_raises(self):
        with pytest.raises(UnsupportedLanguage):
            search_wikihow("anything", lang="xx")

    def test_random_howto_unsupported_language_raises(self):
        with pytest.raises(UnsupportedLanguage):
            RandomHowTo(lang="xx")


class TestMalformedInput:
    def test_missing_title_raises_parse_error(self, monkeypatch):
        _patch_get_html(monkeypatch, {"ThisPageDoesNotExist": NOT_FOUND})
        how = HowTo(
            "https://www.wikihow.com/Special:ThisPageDoesNotExist123456"
        )
        with pytest.raises(ParseError):
            how._parse()

    def test_parse_error_preserves_original_cause(self, monkeypatch):
        # Regression test: `raise ParseError` used to discard the
        # underlying exception, making failures unfixable to debug (this
        # masked the IndexError picture bug above as a bare ParseError).
        _patch_get_html(monkeypatch, {"ThisPageDoesNotExist": NOT_FOUND})
        how = HowTo(
            "https://www.wikihow.com/Special:ThisPageDoesNotExist123456"
        )
        try:
            how._parse()
            pytest.fail("expected ParseError")
        except ParseError as exc:
            assert exc.__cause__ is not None


class _Reply:
    def __init__(self, status=200, text=""):
        self.status_code, self.text = status, text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


def _serve(monkeypatch, answer):
    calls = []

    def get(url, **kwargs):
        calls.append(kwargs)
        return answer(url)

    monkeypatch.setattr(pywikihow.session, "get", get)
    return calls


EMPTY_SEARCH = ('<html><script>mw.config.set({"wgCanonicalSpecialPageName":"LSearch"});'
                '</script><body></body></html>')
BLOCKED = "<html><title>Just a moment...</title></html>"


class TestFailures:
    @pytest.mark.parametrize("status", [403, 429, 500])
    def test_an_error_status_raises(self, monkeypatch, status):
        _serve(monkeypatch, lambda url: _Reply(status, "<html>err</html>"))
        with pytest.raises(requests.HTTPError):
            search_wikihow("x")
        with pytest.raises(requests.HTTPError):
            HowTo("https://www.wikihow.com/Tie-a-Tie").title

    def test_a_block_page_raises(self, monkeypatch):
        _serve(monkeypatch, lambda url: _Reply(200, BLOCKED))
        with pytest.raises(ParseError):
            search_wikihow("x")

    def test_no_match_is_an_empty_list(self, monkeypatch):
        _serve(monkeypatch, lambda url: _Reply(200, EMPTY_SEARCH))
        assert search_wikihow("x") == []

    def test_result_rows_without_a_link_raise(self, monkeypatch):
        page = SEARCH_BITCOIN.decode().replace('class="result_link"', 'class="x"')
        _serve(monkeypatch, lambda url: _Reply(200, page))
        with pytest.raises(ParseError):
            search_wikihow("x")

    def test_no_readable_result_raises(self, monkeypatch):
        search = SEARCH_BITCOIN.decode()
        _serve(monkeypatch,
               lambda url: _Reply(200, search if "search=" in url else BLOCKED))
        with pytest.raises(ParseError):
            search_wikihow("x")

    def test_a_failed_article_request_raises(self, monkeypatch):
        search = SEARCH_BITCOIN.decode()
        _serve(monkeypatch,
               lambda url: _Reply(200, search) if "search=" in url else _Reply(500))
        with pytest.raises(ParseError, match="HTTP 500"):
            search_wikihow("x")

    def test_an_empty_footer_element_is_no_result_row(self, monkeypatch):
        # the saved search page without its rows keeps the empty "sr_text" footer
        page = re.sub(r'<a class="result_link".*?</a>', "", SEARCH_BITCOIN.decode(), flags=re.S)
        assert "result_link" not in page and '<div class="sr_text"></div>' in page
        _serve(monkeypatch, lambda url: _Reply(200, page))
        assert search_wikihow("x") == []

    @pytest.mark.parametrize("dead", [_Reply(404), _Reply(500), _Reply(200, BLOCKED),
                                      requests.ConnectionError("cut")],
                             ids=["404", "500", "blocked", "cut"])
    def test_one_dead_result_keeps_the_hits(self, monkeypatch, caplog, dead):
        category = TIE_A_TIE.decode().replace('"wgNamespaceNumber":0', '"wgNamespaceNumber":14')

        def answer(url):
            if "search=" in url:
                return _Reply(200, SEARCH_BITCOIN.decode())
            if "Category:" in url:
                return _Reply(200, category)
            if url.endswith("/Send-Bitcoins"):
                if isinstance(dead, Exception):
                    raise dead
                return dead
            return _Reply(200, TIE_A_TIE.decode())

        calls = _serve(monkeypatch, answer)
        hits = search_wikihow("x", max_results=-1)
        assert len(hits) == 13  # 15 results, one category, one dead
        (url, error), = hits.failed.items()
        assert url.endswith("/Send-Bitcoins") and isinstance(
            error, (requests.RequestException, ParseError))
        assert "Send-Bitcoins" in caplog.text
        # enough hits: no error, and no request past the last hit
        calls.clear()
        assert len(search_wikihow("x", max_results=1)) == 1
        assert len(calls) == 2
        assert len(list(pywikihow.WikiHow.search("x", max_results=3))) == 3
        hits = []
        with pytest.raises(ParseError, match=r"^1 result page\(s\).*/Send-Bitcoins"):
            for hit in pywikihow.WikiHow.search("x"):
                hits.append(hit)
        assert len(hits) == 13

    def test_timeout_has_a_default_and_can_change(self, monkeypatch):
        calls = _serve(monkeypatch, lambda url: _Reply(200, EMPTY_SEARCH))
        search_wikihow("x")
        monkeypatch.setattr(pywikihow, "timeout", 5)
        search_wikihow("y")
        assert [c["timeout"] for c in calls] == [30, 5]


class TestStepNumbers:
    def test_numbers_count_from_one_in_each_part(self, monkeypatch):
        _patch_get_html(monkeypatch, {"Fold-a-Fitted-Sheet": FOLD_FITTED_SHEET})
        how = HowTo("https://www.wikihow.com/Fold-a-Fitted-Sheet")
        parts = {}
        for step in how.steps:
            parts.setdefault(step.part, []).append(step.number)
        assert len(parts) == 3
        for numbers in parts.values():
            assert numbers == list(range(1, len(numbers) + 1))

    def test_n_steps_reads_the_page(self, monkeypatch):
        _patch_get_html(monkeypatch, {"Tie-a-Tie": TIE_A_TIE})
        assert HowTo("https://www.wikihow.com/Tie-a-Tie").n_steps == 36

    def test_n_steps_of_a_failed_page_raises(self, monkeypatch):
        _patch_get_html(monkeypatch, {"Gone": NOT_FOUND})
        with pytest.raises(ParseError):
            HowTo("https://www.wikihow.com/Gone").n_steps

    def test_a_page_without_steps_raises(self, monkeypatch):
        page = TIE_A_TIE.replace(b"section steps", b"section moves")
        _patch_get_html(monkeypatch, {"Tie-a-Tie": page})
        with pytest.raises(ParseError):
            HowTo("https://www.wikihow.com/Tie-a-Tie").n_steps


class RandomSite(requests.adapters.BaseAdapter):
    """The random page redirects to another article at each request."""

    ARTICLES = {"http://www.wikihow.com/Tie-a-Tie": TIE_A_TIE,
                "http://www.wikihow.com/Fold-a-Fitted-Sheet": FOLD_FITTED_SHEET}

    def __init__(self):
        super().__init__()
        self.requested = []

    def send(self, request, **kwargs):
        self.requested.append(request.url)
        headers, body, status = {}, self.ARTICLES.get(request.url, b""), 200
        if request.url.endswith("Special:Randomizer"):
            turn = sum(u.endswith("Special:Randomizer") for u in self.requested)
            status, headers = 302, {"Location": list(self.ARTICLES)[(turn - 1) % 2]}
        raw = urllib3.HTTPResponse(body=io.BytesIO(body), headers=headers, status=status,
                                   preload_content=False)
        return requests.adapters.HTTPAdapter().build_response(request, raw)

    def close(self):
        pass


def test_random_howto_asks_the_random_page_each_time(monkeypatch):
    site = RandomSite()
    monkeypatch.setitem(pywikihow.session.adapters, "http://", site)
    pywikihow.session.cache.clear()

    first, second = RandomHowTo().title, RandomHowTo().title

    assert (first, second) == ("Tie a Tie", "Fold a Fitted Sheet")
    pywikihow.get_html("http://www.wikihow.com/Tie-a-Tie")
    pywikihow.get_html("http://www.wikihow.com/Tie-a-Tie")
    assert site.requested.count("http://www.wikihow.com/Tie-a-Tie") == 1
    pywikihow.session.cache.clear()


def test_bold_text_inside_a_step_is_kept(monkeypatch):
    page = (b'<h1 class="title_lg"><a href="https://www.wikihow.com/Dry">Dry</a></h1>'
            b'<div class="mf-section-0">Intro</div>'
            b'<div class="section steps sticky"><span class="mw-headline">Steps</span>'
            b'<div class="step"><b>Wipe it.</b> A <b>very</b> dry cloth.</div></div>')
    _patch_get_html(monkeypatch, {"Dry": page})

    step = HowTo("https://www.wikihow.com/Dry", lazy=False).steps[0]

    assert step.summary == "Wipe it."
    assert step.description == "A very dry cloth."
