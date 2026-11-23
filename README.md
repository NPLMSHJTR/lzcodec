# lzcodec

**中文简介** — 用 TypeScript 实现的 LZ77 压缩：32 KB 窗口、3 字节前缀哈希链、最多 64 个候选匹配。24 组四类内容全部逐字节还原；压缩率与 gzip -9 并列展示，差距就是缺失的熵编码。

**English** — An LZ77 codec in TypeScript: 32 KB window, hash chains over 3-byte prefixes, up to 64 candidate matches per position. Twenty-four cases across four content types rebuild byte for byte, with compression ratios shown next to gzip -9.

```console
$ python scripts/demo.py
lzcodec 0.1.0  24 cases  identical 24
  prose   6/6  lz 29.4%  gzip 15.2%
  json    6/6  lz 36.1%  gzip 16.6%
  code    6/6  lz 18.0%  gzip 8.7%
  random  6/6  lz 200.0%  gzip 100.0%
```

## Results

| Content | Cases | Byte-identical | lzcodec | gzip -9 |
| --- | --- | --- | --- | --- |
| Prose | 6 | 6 | 29.4% | 15.2% |
| JSON lines | 6 | 6 | 36.1% | 16.6% |
| Source-like code | 6 | 6 | 18.0% | 8.7% |
| Random bytes | 6 | 6 | 200.0% | 100.0% |

## Why gzip wins

gzip is LZ77 **plus** Huffman coding. This codec is LZ77 only: a literal costs one
tag byte on top of the byte itself, which is why incompressible data expands to
200%. The gap on real text — roughly 2× — is the price of the missing entropy
stage, not a defect in the match search.

Publishing the losing column is the point. A codec that only reports "it
compresses" hides both the expansion on random data and the distance to a mature
implementation.

## Format

```
"LZ1" | varint original length | tokens*
token := 0x00 <byte>                      literal
       | 0x01 <varint len-4> <varint dist> match
```

Matches are limited to 258 bytes and 32 KB back, which keeps the length and
distance varints to at most two bytes each.

## Quick start

```bash
python scripts/demo.py
```

Or by hand:

```bash
node --experimental-strip-types src/lz.ts compress   --input file.bin --out file.lz
node --experimental-strip-types src/lz.ts decompress --input file.lz  --out rebuilt.bin
cmp file.bin rebuilt.bin
```

## Limits

- **No entropy coding.** The most obvious next step; Huffman on literals and
  lengths would roughly halve the ratio on text.
- **Whole file in memory.** No streaming, no block framing, no random access.
- **Single hash chain.** No lazy matching, no optimal parsing, no match
  acceleration for repetitive inputs.
- **Format is private.** No compatibility with gzip, zlib, or any standard; the
  magic bytes make that explicit.

## Repository layout

```
src/lz.ts                     compressor, decompressor, varint, CLI
python/src/lzcodec/harness.py payload generation, round-trip, gzip baseline
python/src/lzcodec/report.py  Markdown report
scripts/demo.py               the whole check in one command
```

## Development

```bash
PYTHONPATH=python/src python -m unittest discover -s python/tests -t python/tests -v
cd python && pip install -e ".[dev]" && ruff check . && mypy
```

## License

MIT. See [LICENSE](LICENSE).
