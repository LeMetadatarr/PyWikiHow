import logging
import re
from urllib.parse import quote, unquote

import bs4
import requests
from pywikihow.exceptions import ParseError, UnsupportedLanguage
from datetime import timedelta
from requests_cache import DO_NOT_CACHE, CachedSession

expire_after = timedelta(hours=1)
session = CachedSession(backend="memory", expire_after=expire_after,
                        urls_expire_after={"*/Special:Randomizer": DO_NOT_CACHE})
#: seconds to wait for a reply; assign another value to change it
timeout = 30
LOG = logging.getLogger(__name__)


def get_html(url):
    headers = {
        'User-Agent': "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:41.0) Gecko/20100101 Firefox/41.0"}
    r = session.get(url, headers=headers, timeout=timeout)
    r.raise_for_status()
    html = r.text.encode("utf8")
    return html


class HowToStep:
    def __init__(self, number, summary=None, description=None, picture=None, part=None, title=None):
        self._number = number
        self._summary = summary
        self._description = description
        self._picture = picture
        self._part = part
        self._title = title

    @property
    def number(self):
        return self._number

    @property
    def summary(self):
        return self._summary

    @property
    def description(self):
        return self._description

    @property
    def picture(self):
        return self._picture

    @property
    def part(self):
        return self._part

    @property
    def title(self):
        return self._title

    def as_dict(self):
        return {"number": self.number,
                "summary": self.summary,
                "description": self.description,
                "picture": self.picture,
                "part": self.part,
                "title": self.title}

    def print(self, extended=False):
        print(self.number, "-", self.summary)
        if extended:
            print(self.description)


class HowTo:
    def __init__(self, url="http://www.wikihow.com/Special:Randomizer",
                 lazy=True):
        self._url = url
        self._title = None
        self._intro = None
        self._steps = []
        self._parsed = False
        if not lazy:
            self._parse()

    def __repr__(self):
        return "HowTo:" + self.title

    @property
    def url(self):
        if not self._parsed:
            self._parse()
        return self._url

    @property
    def title(self):
        if not self._parsed:
            self._parse()
        return self._title

    @property
    def intro(self):
        if not self._parsed:
            self._parse()
        return self._intro

    @property
    def steps(self):
        if not self._parsed:
            self._parse()
        return self._steps

    @property
    def summary(self):
        summary = self.title + "\n"
        for step in self.steps:
            summary += "{n} - ".format(n=step.number) + step.summary + "\n"
        return summary

    @property
    def n_steps(self):
        return len(self.steps)

    def print(self, extended=False):
        if not extended:
            print(self.summary)
        else:
            print(self.title)
            print(self.intro)
            for s in self.steps:
                s.print(extended)

    def _parse_title(self, soup):
        # get title
        html = soup.find_all("h1",
                            {"class": ["title_lg", "title_md", "title_sm"]})[0]
        if not html.find("a"):
            raise ParseError
        else:
            self._url = html.find("a").get("href")
            if not self._url.startswith("http"):
                self._url = "http://" + self._url
            self._title = unquote(self._url.split("/")[-1]).replace("-", " ")

    def _parse_intro(self, soup):
        # get article intro/summary
        intro_html = soup.find("div", {"class": "mf-section-0"})
        if not intro_html:
            raise ParseError
        else:
            sup = intro_html.find("sup")
            if sup:
                for sup in intro_html.find_all("sup"):
                    sup.decompose()
                    intro = intro_html.text
                    self._intro = intro.strip()
            else:
                intro = intro_html.text
                self._intro = intro.strip()

    def _parse_steps(self, soup):
        self._steps = []
        stickys = soup.find_all("div", re.compile("section steps.*sticky"))
        for sticky in stickys:
            stick_title = sticky.find("span", {"class": "mw-headline"})
            stick_name = sticky.find("div", {"class": "altblock"})
            if not stick_name:
                stick_name = ''
            else:
                stick_name = stick_name.text.strip()
            # sections without a method label are told apart by their headline
            part = stick_name
            if not part and len(stickys) > 1:
                part = stick_title.text.strip()
            step_html = sticky.find_all("div", {"class": "step"})
            for (html_count, html) in enumerate(step_html, 1):
                # This finds and cleans weird tags from the step data
                if html.script:
                    for script in html.find_all("script"):
                        script.decompose()
                if html.sup:
                    for sup in html.find_all("sup"):
                        sup.decompose()
                summary = html.find("b").text

                for _extra_div in html.find("b").find_all("div"):
                    summary = summary.replace(_extra_div.text, "")

                step = HowToStep(html_count, summary, part=part)
                ex_step = html
                ex_step.find("b").decompose()
                step._description = ex_step.text.strip()
                if stick_name:
                    step._title = stick_title.text.strip()
                self._steps.append(step)
        if not self._steps:
            raise ParseError("no steps found")

    def _parse_pictures(self, soup):
        # Step pictures are not nested inside their "step" div. Each one is
        # identified by a "Step-<n>" token in its href, where <n> is the
        # 1-based step number counting across the whole article (not reset
        # per part), which lines up with the flat, DOM-ordered self._steps
        # list. The intro/summary image has no such token and is skipped.
        for link in soup.find_all("a", {"class": "image"}):
            match = re.search(r"Step-(\d+)", link.get("href", ""))
            if not match:
                continue
            index = int(match.group(1)) - 1
            if not 0 <= index < len(self._steps):
                continue
            img = link.find("img")
            if not img:
                continue
            pic = img.get("data-src") or img.get("src")
            if pic:
                self._steps[index]._picture = pic

    def _parse(self, html=None):
        try:
            if html is None:
                html = get_html(self._url)
            soup = bs4.BeautifulSoup(html, 'html.parser')
            self._parse_title(soup)
            self._parse_intro(soup)
            self._parse_steps(soup)
            self._parse_pictures(soup)
            self._parsed = True
        except requests.RequestException:
            raise
        except Exception as e:
            raise ParseError(str(e)) from e

    def as_dict(self):
        return {
            "title": self.title,
            "url": self._url,
            "intro": self._intro,
            "n_steps": len(self.steps),
            "steps": [s.as_dict() for s in self.steps]
        }


def RandomHowTo(lang="en"):
    lang = lang.split("-")[0].lower()
    if lang not in WikiHow.lang2url:
        raise UnsupportedLanguage
    url = WikiHow.lang2url[lang] + "Special:Randomizer"
    return HowTo(url)


class WikiHow:
    lang2url = {
        "en": "http://www.wikihow.com/",
        "es": "http://es.wikihow.com/",
        "pt": "http://pt.wikihow.com/",
        "it": "http://www.wikihow.it/",
        "fr": "http://fr.wikihow.com/",
        "ru": "http://ru.wikihow.com/",
        "de": "http://de.wikihow.com/",
        "zh": "http://zh.wikihow.com/",
        "nl": "http://nl.wikihow.com/",
        "cz": "http://www.wikihow.cz/",
        "id": "http://id.wikihow.com/",
        "jp": "http://www.wikihow.jp/",
        "hi": "http://hi.wikihow.com/",
        "th": "http://th.wikihow.com/",
        "ar": "http://ar.wikihow.com/",
        "ko": "http://ko.wikihow.com/",
        "tr": "http://www.wikihow.com.tr/",
        "vn": "http://www.wikihow.vn/",
    }

    @staticmethod
    def search(search_term, max_results=-1, lang="en"):
        """Yield the articles of the search results.

        A failed search page raises at once. A result page that cannot be
        read is logged and skipped. When that leaves fewer than
        ``max_results`` hits, one :class:`ParseError` that names the failed
        pages follows the last hit.
        """
        failed = {}
        hits = 0
        for how_to in WikiHow._search(search_term, max_results, lang, failed):
            hits += 1
            yield how_to
        if failed and not 0 < max_results <= hits:
            raise _unreadable(failed)

    @staticmethod
    def _search(search_term, max_results, lang, failed):
        """Yield the readable hits and put the other pages into ``failed``."""
        lang = lang.split("-")[0].lower()
        if lang not in WikiHow.lang2url:
            raise UnsupportedLanguage
        search_url = WikiHow.lang2url[lang] + \
                     "wikiHowTo?search=" + quote(search_term)
        html = get_html(search_url)
        soup = bs4.BeautifulSoup(html, 'html.parser')
        links = soup.find_all('a', attrs={'class': "result_link"})
        # without a link, only a search page with no result rows means no match
        if not links and (b'"wgCanonicalSpecialPageName":"LSearch"' not in html
                          or soup.find(class_="result")):
            raise ParseError("not a search result page: " + search_url)
        hits = 0
        for link in links:
            url = link.get('href')
            if not url.startswith("http"):
                url = "http://" + url
            how_to = HowTo(url)
            try:
                page = get_html(url)
                # a category or another wiki namespace is not an article
                if re.search(rb'"wgNamespaceNumber":[1-9]', page):
                    continue
                how_to._parse(page)
            except (requests.RequestException, ParseError) as e:
                LOG.warning("search result %s not read: %s", url, e)
                failed[url] = e
                continue
            yield how_to
            hits += 1
            if 0 < max_results <= hits:
                return


class SearchResults(list):
    """The hits of a search. ``failed`` maps each result page that could not
    be read to its error."""

    def __init__(self):
        super().__init__()
        self.failed = {}


def _unreadable(failed):
    named = "; ".join(f"{url}: {e}" for url, e in failed.items())
    return ParseError(f"{len(failed)} result page(s) could not be read: {named}")


def search_wikihow(query, max_results=10, lang="en"):
    """The readable hits as a :class:`SearchResults`. Raises
    :class:`ParseError` when there is no hit and a result page failed."""
    results = SearchResults()
    results.extend(WikiHow._search(query, max_results, lang, results.failed))
    if results.failed and not results:
        raise _unreadable(results.failed)
    return results


if __name__ == "__main__":
    how = HowTo('https://pt.wikihow.com/Contar-C%C3%A9lulas-no-Google-Planilhas-no-Windows-ou-Mac', lazy=False)
    # how = RandomHowTo("it")
    # how.print()

    # for how_to in WikiHow.search("comprar bitcoin", lang="pt"):
    #     how_to.print()
    #     break

    # for how_to in WikiHow.search("buy bitcoin"):
    #     how_to.print()
    #     break
