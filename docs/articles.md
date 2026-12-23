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

`as_dict()` gives `title`, `url`, `intro`, `n_steps` and `steps`, a list of dictionaries. `print()` writes the summary, and `print(extended=True)` writes the title, the introduction and each step with its description. A `HowToStep` has `as_dict()` and `print(extended=False)` too.

| `HowToStep` | Content |
| :--- | :--- |
| `number` | Counts from 1 in each part |
| `summary` | The bold first sentence |
| `description` | The rest of the step |
| `picture` | URL of the picture, or `None` |
| `part` | Name of the part, empty for a single part without a name |
| `title` | Heading of the part for a named method, else `None` |

`part` and `number` together name a step. The package reads no tips and no warnings.

## Languages

`RandomHowTo(lang)` and the search functions take a language code. A region such as `pt-BR` counts as `pt`. The codes are `en`, `es`, `pt`, `it`, `fr`, `ru`, `de`, `zh`, `nl`, `cz`, `id`, `jp`, `hi`, `th`, `ar`, `ko`, `tr` and `vn`. These are the codes of the package: `cs`, `ja` and `vi` are not among them. Another code raises `UnsupportedLanguage`, a `ValueError`.

---
[← Prev](index.md) · [Home](index.md) · [Next →](search.md)
