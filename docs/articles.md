# Articles
<!-- agent-hint
covers: HowTo, HowToStep, RandomHowTo, languages
source: pywikihow/__init__.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: search.md
-->

`HowTo(url)` is one article. It sends its request at the first use of a field. `HowTo(url, lazy=False)` sends it at once.

```py
import pywikihow

how_to = pywikihow.HowTo("https://www.wikihow.com/Train-a-Dog")
how_to.print(extended=True)
random_article = pywikihow.RandomHowTo("pt")
```

`HowTo()` without a URL is the random article page in English.

## Fields

| `HowTo` | Content |
| :--- | :--- |
| `title` | Words of the article address |
| `url` | Address from the title link of the page |
| `intro` | Introduction, without footnote numbers |
| `steps` | List of `HowToStep` |
| `n_steps` | Number of steps |
| `summary` | Title and one line for each step |

`as_dict()` gives `title`, `url`, `intro`, `n_steps` and `steps`. `print()` writes the summary.

| `HowToStep` | Content |
| :--- | :--- |
| `number` | Counts from 1 in each part |
| `summary` | The bold first sentence |
| `description` | The rest of the step |
| `picture` | URL of the picture, or `None` |
| `part` | Name of the part, empty for an article with one part |
| `title` | Heading of the part for a named method, else `None` |

`part` and `number` together name a step. The package reads no tips and no warnings.

## Languages

`RandomHowTo(lang)` and the search functions take a language code. A region such as `pt-BR` counts as `pt`. The codes are `en`, `es`, `pt`, `it`, `fr`, `ru`, `de`, `zh`, `nl`, `cz`, `id`, `jp`, `hi`, `th`, `ar`, `ko`, `tr` and `vn`. Another code raises `UnsupportedLanguage`, a `ValueError`.

---
[← Prev](index.md) · [Home](index.md) · [Next →](search.md)
