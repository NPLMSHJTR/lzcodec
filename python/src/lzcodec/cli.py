"""Command-line interface for lzcodec's harness."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .harness import run
from .report import write_report

EXIT_OK = 0
EXIT_ERROR = 2


def cmd_run(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir)
    result = run(workdir, cases_per_kind=args.cases, seed=args.seed)
    report = write_report(result, workdir / "reports")
    print(f"lzcodec {__version__}  {result['cases']} cases  identical {result['identical']}")
    for kind, row in result["by_kind"].items():
        print(
            f"  {kind:<7} {row['identical']}/{row['cases']}  "
            f"lz {row['median_ratio']:.1%}  gzip {row['median_gzip']:.1%}"
        )
    print(f"report: {report}")
    return EXIT_OK if result["identical"] == result["cases"] else EXIT_ERROR


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lzcodec", description="Check an LZ77 codec round-trip and compare ratios with gzip."
    )
    parser.add_argument("--version", action="version", version=f"lzcodec {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)
    run_cmd = subparsers.add_parser("run", help="compress and decompress generated payloads")
    run_cmd.add_argument("--cases", type=int, default=6, help="cases per content type")
    run_cmd.add_argument("--seed", type=int, default=12)
    run_cmd.add_argument("--workdir", default="lzcodec-run")
    run_cmd.set_defaults(func=cmd_run)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, OSError) as error:
        print(f"lzcodec: {error}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
