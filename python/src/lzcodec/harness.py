"""Round-trip and ratio harness for lzcodec.

Four content types are used because a dictionary coder's ratio depends on
repetition: prose, JSON, source-like text, and incompressible bytes. gzip is the
baseline at maximum level, so the gap shows what the missing entropy stage costs.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import random
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
TOOL = ROOT / "src" / "lz.ts"
WORDS = [
    "alpha",
    "bravo",
    "charlie",
    "delta",
    "echo",
    "foxtrot",
    "golf",
    "hotel",
    "india",
    "juliet",
    "kilo",
    "lima",
    "system",
    "network",
    "service",
    "cluster",
    "latency",
    "throughput",
    "request",
    "response",
    "cache",
]


def make_payload(kind: str, seed: int, size: int = 300_000) -> bytes:
    rng = random.Random(seed)
    if kind == "random":
        return bytes(rng.randrange(256) for _ in range(size))
    if kind == "json":
        rows: list[str] = []
        while sum(len(row) for row in rows) < size:
            rows.append(
                json.dumps(
                    {
                        "id": rng.randrange(1_000_000),
                        "region": rng.choice(("east", "west", "north")),
                        "amount": round(rng.uniform(1, 900), 2),
                    }
                )
                + "\n"
            )
        return "".join(rows).encode()[:size]
    if kind == "code":
        lines: list[str] = []
        while sum(len(line) for line in lines) < size:
            lines.append(f"    const value{rng.randrange(1000)} = compute(input, {rng.randrange(50)});\n")
        return "".join(lines).encode()[:size]
    chunks: list[str] = []
    while sum(len(chunk) for chunk in chunks) < size:
        chunks.append(" ".join(rng.choice(WORDS) for _ in range(rng.randint(8, 16))) + "\n")
    return "".join(chunks).encode()[:size]


def run_tool(command: str, source: Path, target: Path) -> None:
    subprocess.run(
        [
            "node",
            "--experimental-strip-types",
            str(TOOL),
            command,
            "--input",
            str(source),
            "--out",
            str(target),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def run(workdir: Path, cases_per_kind: int = 6, seed: int = 12) -> dict[str, Any]:
    workdir.mkdir(parents=True, exist_ok=True)
    kinds = ("prose", "json", "code", "random")
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for kind_index, kind in enumerate(kinds):
        for case in range(cases_per_kind):
            payload = make_payload(kind, seed + kind_index * 100 + case)
            source = workdir / "input.bin"
            packed = workdir / "input.lz"
            rebuilt = workdir / "rebuilt.bin"
            source.write_bytes(payload)
            run_tool("compress", source, packed)
            run_tool("decompress", packed, rebuilt)
            identical = (
                hashlib.sha256(rebuilt.read_bytes()).hexdigest() == hashlib.sha256(payload).hexdigest()
            )
            ratio = packed.stat().st_size / len(payload)
            gzip_ratio = len(gzip.compress(payload, 9)) / len(payload)
            rows.append(
                {
                    "kind": kind,
                    "identical": identical,
                    "ratio": round(ratio, 4),
                    "gzip_ratio": round(gzip_ratio, 4),
                    "bytes": len(payload),
                }
            )
            if not identical:
                failures.append({"kind": kind, "case": case})

    by_kind: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_kind.setdefault(row["kind"], []).append(row)
    summary = {}
    for kind, items in by_kind.items():
        ratios = sorted(item["ratio"] for item in items)
        gzips = sorted(item["gzip_ratio"] for item in items)
        summary[kind] = {
            "cases": len(items),
            "identical": sum(1 for item in items if item["identical"]),
            "median_ratio": round(ratios[len(ratios) // 2], 4),
            "median_gzip": round(gzips[len(gzips) // 2], 4),
        }
    return {
        "cases": len(rows),
        "identical": sum(1 for row in rows if row["identical"]),
        "failures": failures,
        "by_kind": summary,
    }
