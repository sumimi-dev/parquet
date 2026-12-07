---
title: "Is BYTE_STREAM_SPLIT worth it? Under zstd, it is a loss"
description: "BYTE_STREAM_SPLIT is the encoding everyone recommends for float columns. Measured under zstd it made our test file 39% bigger, and it is why DuckDB's v2 file can come out larger than its v1."
lede: "It splits a float's bytes into streams — which is exactly what zstd likes to do *across* values. The advice was written for codecs that do not compress at all."
date: 2026-12-07
canonical: "https://sumimi.dev/parquet/best-practices/byte-stream-split/"
---

## The advice

BYTE_STREAM_SPLIT is the encoding for float columns. It takes the eight bytes
of a double and writes them as eight separate streams, so a codec that likes
similar bytes next to each other can find them. It is widely recommended, and
DuckDB applies it by default when it writes Parquet version 2.

## What we measured

Our test data: 200,000 rows, five columns — a sequential id, a monotonic
timestamp, a low-cardinality region, a medium-cardinality path, and a random
double. Written with zstd level 3, row groups of 100,000 rows.

| | bytes |
|---|---:|
| v2, the float column plain | 1,505,040 |
| v2, the float column BYTE_STREAM_SPLIT | 2,092,729 |
| | **+39.0%** |

The same data through DuckDB's writer, which applies BYTE_STREAM_SPLIT to the
float column in v2:

| | bytes |
|---|---:|
| DuckDB v1, level 3 | 1,915,298 |
| DuckDB v2, level 3 | 2,107,554 |
| | **+10.0%** |

**That is why a v2 file can come out larger than a v1 file** — and it is worth
knowing, because v2 is otherwise the better format (its delta encodings win
back more than BYTE_STREAM_SPLIT loses).

## When it does not cost anything

On our real dataset — 2.9 million rows, 30 columns, of which the float
columns are empty — DuckDB's v2 file is *smaller* than its v1:

| | bytes |
|---|---:|
| DuckDB v1, level 3 | 64,724,232 |
| DuckDB v2, level 3 | 64,526,064 |
| | −0.3% |

Because there was no float data to rearrange, BYTE_STREAM_SPLIT cost nothing,
and the delta encoding on the integer columns won instead. **So the honest
statement is conditional**: BYTE_STREAM_SPLIT is a loss *when there are float
values to write*, and free when there are not.

## Why

zstd finds matches across the byte stream it is given. A double's eight bytes
are not random — the exponent bytes repeat, the mantissa's high bytes repeat
— so PLAIN gives zstd long, repeated sequences to match.

BYTE_STREAM_SPLIT takes those bytes apart. The exponent stream becomes one
page of almost-identical bytes, and the mantissa streams become eight pages of
noise. zstd now has nothing to match across values, and the split costs eight
pages of headers and eight separate compression contexts.

The advice was written for the case where the data is not compressed at all —
then rearranging the bytes is free, and a codec that only matches within a
value can still find the patterns. **Under zstd, the rearrangement gives away
the structure the codec was using.**

## What to do instead

- **Leave float columns plain** under zstd or brotli. That is what the writer
  in `parquet-cli` does by default.
- If you must write Parquet v2, check that your writer's v2 default is not
  applying BYTE_STREAM_SPLIT behind your back.

## Check your own file

```sh
pqt columns file.parquet
```

The `encodings` column of every column says which encodings its pages use. A
float column with `BYTE_STREAM_SPLIT` in there is the thing to look at.

## Reproducing this

The experiment is
[`lab/04-shapes.luau`](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/04-shapes.luau)
in the tool's repository. Same rows, same row group size, one variable.

## One more thing this page is not saying

BYTE_STREAM_SPLIT is not broken. It is the right encoding for a codec that
does not compress the data itself, and it is why the Parquet format has it.
The mistake is assuming it helps when the codec underneath is good.
