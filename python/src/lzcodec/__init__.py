"""lzcodec: an LZ77 codec checked for round-trip and measured against gzip."""

from __future__ import annotations

__version__ = "0.1.0"

from .harness import make_payload, run  # noqa: E402

__all__ = ["__version__", "make_payload", "run"]
