"""Markdown report for lzcodec."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def write_report(result: dict[str, Any], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        "# lzcodec report",
        "",
        f"- cases: {result['cases']}",
        f"- byte-identical round-trips: {result['identical']}/{result['cases']}",
        "",
        "| content | cases | identical | lzcodec | gzip -9 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for kind, row in result["by_kind"].items():
        lines.append(
            f"| {kind} | {row['cases']} | {row['identical']} | "
            f"{row['median_ratio']:.1%} | {row['median_gzip']:.1%} |"
        )
    lines.extend(
        [
            "",
            "## Why gzip wins",
            "",
            "gzip is LZ77 followed by Huffman coding; this codec is LZ77 alone. The "
            "gap between the two columns is the price of the missing entropy stage, "
            "not a bug in the dictionary search. On random bytes both exceed 100%, "
            "because literals must be tagged.",
        ]
    )
    path = out_dir / "report.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return path
