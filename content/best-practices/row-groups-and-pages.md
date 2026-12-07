---
title: "Row groups and data pages: the sizes that actually matter"
description: "Arrow's default puts 20,000 rows in a data page. One page per row group instead is 1–6% smaller — and the page index is a fixed cost every reader pays before it reads anything."
lede: "A page carries its own header and its own compressor window, so a file made of many small pages pays for that many times. The advice to check your page sizes before blaming the codec is right; here is the size of the effect."
date: 2026-12-07
canonical: "https://sumimi.dev/parquet/best-practices/row-groups-and-pages/"
---

## The two structures

A Parquet file is a stack of **row groups**; each row group holds **pages**;
each page has a small header and a compressed payload. The reader's path
through it:

1. read the **footer** (the metadata: schema, statistics, where everything is);
2. optionally read the **page index** (the per-page statistics) and the
   **bloom filters**;
3. read the row groups that could contain the rows it wants.

Steps 1 and 2 are paid **before any data is read**, and they scale with the
number of row groups and pages, not with the data.

## The page size effect

Arrow's writer puts **20,000 rows in a data page** by default. On a narrow
column that page is small — a few kilobytes — and it carries its own header
and its own compressor window, so the codec never sees enough bytes to find
the patterns it is good at.

One page per row group instead, on our real dataset (2.9 million rows, 30
columns, row groups of 120,505 rows):

| | bytes |
|---|---:|
| Arrow's default (20,000 rows per page) | 58,015,865 |
| one page per row group | 55,679,782 |
| | **−4.0%** |

The range across our datasets is **1–6%**. It is not the biggest lever, and
it is free: it is a setting.

The cost is granularity. Fewer, bigger pages means less fine-grained skipping:
a reader can skip a row group, but not a page inside it, if there is only one
page. With 20,000-row pages, a reader can skip pages within a row group.

**That is the trade, and it is a trade you can measure** — the tool reports
the page count of a file, so you can see what you are giving up:

```sh
pqt page file.parquet --column id
```

It prints every page: where it is, how big it is before and after
compression, which encoding it uses, and the first bytes of it.

## The page index is a fixed cost

The page index (the column index and the offset index) holds per-page
statistics. It is written **after the data**, so a reader has to fetch that
region before it can skip anything.

On our real dataset the index is **122,499 bytes** and the bloom filters
**11,836,137** — the filters are 97% of the file's metadata cost.

Turning the page index off makes the file smaller and costs you page-level
pruning. The row group statistics stay, so row-group-level skipping still
works.

## What the numbers are for one lookup

Here is the whole bill for a single point lookup on our test data, with the
tool doing the arithmetic:

| | bytes |
|---|---:|
| the footer and the page index, read before any data | 6,633 |
| the row groups that could hold the value | 2,104 |
| **total** | **8,737** |

**On a small file the fixed cost is the story**: the reader paid three times
the data before it read a single row. On a large file the same fixed cost is
noise.

## The rules that follow

- **Size the page, not just the row group.** A row group of 100,000 narrow
  rows makes six pages of nothing.
- **Know what your reader pays first.** The footer and the page index, every
  time, before any data.
- **Bloom filters are a fixed cost with a variable payoff.** DuckDB writes them
  by default; on our real dataset they were 1.8 MB, and on a file where a
  lookup touches 8 KB of data that is a bad trade.

## Check your own file

```sh
pqt info file.parquet
pqt page file.parquet --column id
pqt lookup file.parquet --column id --op ">" --value 19000
```

The first says how the file's bytes are divided. The second says how it is
laid out inside. The third says what a reader pays for one question.

## Reproducing this

[`lab/06-page-bytes.luau`](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/06-page-bytes.luau)
and
[`lab/11-lookup-bytes.luau`](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/11-lookup-bytes.luau).
