---
title: "Parquet, measured"
description: "Best practices for Parquet with the numbers behind them: what actually makes a file smaller, what makes a lookup cheaper, and which of the usual advice does not survive measurement."
lede: "Every rule on these pages has a number behind it — the same rows, the same machine, the same row group size. Where the usual advice is wrong, we say so and show the measurement."
date: 2026-12-07
canonical: "https://sumimi.dev/parquet/"
---

## What this is

Most writing about Parquet is one of two things: a **specification** (accurate, and
silent about what to do) or a **blog post** (advice, and no numbers). So every
decision gets gambled on again: which codec, how big a row group, sort or not,
dictionary or not, which encoding, keep the page index, is a bloom filter worth
it.

This library is the third thing: **rules with the measurement attached**. Same
rows, same machine, same row group size, one variable per experiment. Where the
usual advice is wrong — or right for a reason nobody states — we say so and show
what we measured.

Everything here is reproducible with an open tool:
[`parquet-cli`](https://github.com/sumimi-dev/parquet-cli) (`pqt`), and the
experiments live in its `lab/` directory, one file each, in Lua.

## Where the usual advice does not survive

| What you will read elsewhere | What we measured |
|---|---|
| "Use BYTE_STREAM_SPLIT for float columns — up to 28% smaller" | **It is a loss under zstd.** It splits a float's bytes into streams, which is exactly what zstd likes to do *across* values. Turning it on made our test file **39% larger** (1,505,040 → 2,092,729 bytes). DuckDB applies it by default in v2 — on data with a real float column that made its v2 file **10% larger than its v1** (1,915,298 → 2,107,554); where the float columns are empty it costs nothing, and the delta encoding on the integer columns wins instead. |
| "Turn the dictionary off for high-cardinality columns" | Right, but the reason is **bytes**, not cardinality. A column of 16-byte ids with 47% different values: dictionary 4,625,464 bytes, plain 2,299,646. The rule we ship weighs the dictionary in bytes against the values it replaces. |
| "Push the compression level to 9 or 19" | **Switching codec is worth an order of magnitude more than the level.** Same rows: snappy 90,144 bytes, zstd level 1 30,417, zstd level 19 29,707. The level is worth 2%; the codec is worth 66%. |
| "Sorting your data makes the file 27% smaller" | True, and the bigger effect is on **reads**. Sorted, a lookup reads 8,737 bytes; the same rows shuffled, 42,516 — **4.9× the bytes**, because the row groups stop being skippable. |
| "The 20,000-row page limit silently binds first" | True, and here is the size of it: one page per row group instead of one page per 20,000 rows is **1–6% smaller**. Every page carries its own header and its own compressor window. |

## The library

- **[Open a file in your browser](playground/)** — the measuring tool,
  compiled to WebAssembly: pick a Parquet file and see what every command
  says about it. Nothing is uploaded.
- **Best practices, measured** — the pages below; each one is a question
  somebody actually asks, answered with numbers and a script you can run.
- **[Tools](tools/parquet-cli/)** — the CLI that measures all of it.
- **[Methodology](methodology/)** — how an experiment here is set up, and the
  three rules that keep the numbers comparable.

## Why it is here

We build [Sumimi](https://github.com/sumimi-dev/sumimi), an open-source
analytics product whose cold tier is Parquet. Its storage decisions are
measured, not guessed, and this is where the measurements are published —
including the ones that turned out to contradict what we expected.

## Reproducing anything here

Every number on these pages came from a script in the tool's `lab/` directory,
run on the same rows with the same settings. If a page quotes a number, the
script that produced it is named, and the conditions it was measured under are
on the page.
