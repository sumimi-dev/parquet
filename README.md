# Parquet, measured

**The best practices for Parquet, with the numbers behind them.**

Every rule on these pages was measured: the same rows, the same machine, the
same row group size, one variable per experiment. Where the usual advice is
wrong — or right for a reason nobody states — the page says so and shows the
measurement.

The site lives at **[sumimi.dev/parquet/](https://sumimi.dev/parquet/)** for
now. It is its own domain later; the pages are written so that moving them is
a redirect, not a rewrite.

## What is here

| | |
|---|---|
| `content/` | the articles, in Markdown, with their front matter |
| `scripts/build.py` | turns them into the pages in `site/` — the standard library only |
| `site/` | the pages (plain HTML, one stylesheet, no build step to serve them) |
| [parquet-cli](https://github.com/sumimi-dev/parquet-cli) | the tool that measured all of it (`pqt`) |
| [dudb](https://github.com/sumimi-dev/dudb) | DuckDB 2.0 packaged for agents — it writes the other side of every comparison |

## Building

```sh
python3 scripts/build.py
```

The pages are plain HTML and one stylesheet — the same shape the
[Sumimi site](https://github.com/sumimi-dev/sumimi) already uses, so the two
can sit under one domain and look like one place.

The pages live under `/parquet/` today. To build them for a domain of their
own, point the build at it:

```sh
PARQUET_SITE_ROOT=/ python3 scripts/build.py
```

## The rule the whole library follows

**A number without its conditions is folklore with extra steps.** So every
page states the rows, the row group size, the codec and level, and the tool
version it was measured on — and every experiment is a script in the tool's
`lab/` directory, so the number can be produced again rather than believed.

The first version of this library's headline claimed we wrote Parquet 2.4%
smaller than DuckDB. It was wrong — DuckDB writes bloom filters by default
and we did not, so it was not a comparison. With the same features on both
sides we were **0.8% bigger**. That correction is published on the site on
purpose.

## Licence

Apache-2.0.
