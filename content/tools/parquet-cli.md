---
title: "parquet-cli: the tool that measures all of this"
description: "pqt is a Parquet CLI for agents and people: it measures a file, says what could be better, writes it another way to see what it weighs, and can be driven from Lua."
lede: "Everything on this site was measured with it. Every command has a JSON form, and the whole command line is available from Lua — which is how the experiments are written."
date: 2026-12-07
canonical: "https://sumimi.dev/parquet/tools/parquet-cli/"
---

## Install

```sh
cargo install parquet-cli
```

The binary is called `pqt`.

## What it does

```sh
pqt info events.parquet --lookup-cost   # the file's facts, and what one lookup reads
pqt columns events.parquet --scan       # per column: values, nulls, bounds, bytes
pqt advise events.parquet               # what could be better about this file
pqt compare shards/                     # where several files disagree
pqt bench events.parquet --with "zstd:19"  # what it would weigh written that way
pqt sort events.parquet --by id --out sorted.parquet
pqt page events.parquet --column id     # every page: where, how big, the first bytes
pqt lookup events.parquet --column id --op ">" --value 100  # what a lookup reads
pqt validate events.parquet             # is the file sound?
```

Every command takes `--json` and then prints one object on stdout, so the
caller is usually a program rather than a person.

## The vocabulary is DuckDB's

The settings are named after DuckDB's `COPY ... TO` options, so somebody who
knows DuckDB already knows them:

```sh
pqt bench events.parquet --with "compression=zstd" --with "compression_level=19"
pqt bench events.parquet --with "row_group_size=1000"
pqt bench events.parquet --with "dictionary=off"
pqt bench events.parquet --with "write_bloom_filter=on"
```

The short forms work too (`zstd:19`, `row-group:1000`, `dictionary:off`). A
misspelled option is an error, and an option that is not implemented says so —
nothing is quietly ignored.

## Driving it from Lua

The whole command line is available from a script, which is how the
experiments on this site are written:

```lua
local facts = pqt.info("file.parquet")
local cost  = pqt.lookup("file.parquet", { column = "id", op = ">", value = 19000 })
local bench = pqt.bench("file.parquet", { compression = "zstd", compression_level = 19 })
local written = pqt.write("out.parquet", { { id = 1, country = "US" } },
                          { compression = "zstd", parquet_version = "v2" })
```

```sh
pqt script experiment.luau file.parquet
```

The standard library the scripts get: `io`, `json`, `csv`, and the file part
of `os` (`execute`, `getenv`, `listdir`, `mkdir`, `remove`, `rename`, `stat`).

## The experiments are in the repository

`lab/` has one file per experiment. Each file starts with **how the same
measurement was done outside the tool** — Python, or Rust — and then the
version that runs here:

- [metadata cost](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/01-metadata-cost.luau)
- [column by column](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/02-column-diff.luau)
- [the compression-level curve](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/03-level-curve.luau)
- [shapes and encodings](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/04-shapes.luau)
- [the matrix](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/05-matrix.luau)
- [the page bytes](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/06-page-bytes.luau)
- [what that stretch of bytes is](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/07-thrift-sniff.luau)
- [the account, per column](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/08-page-bloom-index.luau)
- [are the values the same](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/09-verify.luau)
- [DuckDB's rule for bloom filters](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/10-bloom-rules.luau)
- [what a lookup reads](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/11-lookup-bytes.luau)
- [each page's range](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/12-page-stats.luau)
- [Lua against Python](https://github.com/sumimi-dev/parquet-cli/blob/main/lab/13-two-languages.luau)

## For agents

There is a skill for it: [`skill/SKILL.md`](https://github.com/sumimi-dev/parquet-cli/blob/main/skill/SKILL.md).
It is the short version of this page — the vocabulary, the three or four
things worth doing, and the traps.

## Also: DuckDB, packaged for agents

[`dudb`](https://github.com/sumimi-dev/dudb) is DuckDB 2.0 with the parts an
agent needs: a query linter, a sqllogictest runner, a Lua data generator, an
HTTP door, and an MCP server. The experiments here use it to write the other
side of every comparison, so both sides are the same rows.
