---
title: "What sorting your Parquet is really worth"
description: "Sorting makes the file 48% smaller — and it makes a lookup read 4.9 times fewer bytes, because the row groups stop overlapping. The second effect is the one that matters."
lede: "Everyone quotes the file size. The bigger effect is on reads: the same rows, sorted or not, differ by nearly five times in the bytes a lookup has to fetch."
date: 2026-12-07
canonical: "https://sumimi.dev/parquet/best-practices/sorting/"
---

## Two effects, one cause

Sorting the rows before writing them does two things at once:

1. **Similar values end up next to each other**, so the compressor has less to
   work with and the file gets smaller.
2. **Each row group's min and max stop overlapping**, so a reader can skip
   the row groups that cannot contain the value it is looking for.

The second effect is the one that decides whether a query is cheap, and it is
much bigger than the first.

## What we measured

20,000 rows — a sequential id, a low-cardinality country, one constant
column — written with zstd level 1, row groups of 2,000 rows. The only
difference between the two files is the order of the rows.

| | the file | a lookup for `id > 19000` |
|---|---:|---:|
| sorted | 30,417 bytes | **8,737 bytes** (1 of 10 row groups) |
| shuffled | 45,086 bytes | **42,516 bytes** (10 of 10 row groups) |
| | **+48.2%** | **4.9× the bytes** |

Two things to notice. The file is 48% bigger when shuffled — that is the
number everybody quotes. And the lookup reads **4.9 times as many bytes**,
because with shuffled rows every row group's range covers the whole id space,
so every row group *might* contain the value and every one has to be read.

## Why the statistics stop working

A row group's statistics are its minimum and maximum. A reader asks: could my
value be between these two? If the groups are sorted, each one covers its own
slice of the id space and the answer is "no" for all but one.

Shuffled, every group spans the entire range, so the answer is "maybe" for
all of them — and "maybe" means the reader reads them. **This is the most
common reason teams conclude that Parquet statistics do not work.**

## What to sort by

The column you filter on. Not the column you aggregate on, and not the one
that looks tidy:

- A **point lookup** (`WHERE id = 42`) wants the sort key to be the id.
- A **range** (`WHERE created_at > '2026-01-01'`) wants the timestamp.
- Sorting by two columns (`day, customer_id`) is fine, and the first one
  decides how much gets skipped.

In our own product the sort key is the day, then the visit id, then the event
id inside the visit — the order that lets a query skip days first, then
visits, then events.

## The cost of sorting

Sorting is not free: it is a pass over the data, and for data larger than
memory it is an external sort. Three ways to pay less:

- **Sort once, at the cold tier.** If your rows are written in arrival order
  and sealed into Parquet later, sort them there, not on the hot path.
- **Sort a narrow projection.** You only need the key columns in memory to
  sort; the rest can be carried along.
- **Check whether it is already sorted.** A column that is already in order
  costs nothing to keep in order.

## Check your own file

```sh
pqt advise file.parquet
```

A `not-sorted` warning means the row groups' ranges overlap — a reader cannot
skip anything. And this is the number for the other side of it:

```sh
pqt lookup file.parquet --column id --op ">" --value 19000
```

It says how many bytes a reader has to fetch to answer that predicate: the
metadata it must read first, plus the row groups that might contain the
value.

## Reproducing this

[`lab/11-lookup-bytes.luau`](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/11-lookup-bytes.luau)
— the same rows, written twice, one variable changed.
