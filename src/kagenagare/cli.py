"""Command line interface: ``kagenagare diagnose|redact``."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .classify import diagnose
from .connectors import normalize
from .llm import LLMError, analyze
from .models import Cloud
from .redact import redact
from .report import FORMATS


def _read(path: str) -> str:
    """Read UTF-8 text (BOM tolerated); undecodable bytes are replaced, never fatal."""
    if path == "-":
        buf = getattr(sys.stdin, "buffer", None)
        if buf is not None:
            return buf.read().decode("utf-8-sig", errors="replace")
        return sys.stdin.read().removeprefix("﻿")
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        return fh.read()


def _write(text: str) -> None:
    """Print ``text``; on a console that cannot encode it, escape instead of crashing."""
    try:
        sys.stdout.write(text)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, "encoding", None) or "ascii"
        sys.stdout.write(text.encode(enc, "backslashreplace").decode(enc))


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="kagenagare",
        description="Kagenagare (影流): diagnose failed cloud data pipeline runs. Read-only.",
    )
    p.add_argument("--version", action="version", version=f"kagenagare {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("diagnose", help="diagnose failed runs from cloud JSON output")
    d.add_argument("file", help="JSON file from the cloud CLI/API, or '-' for stdin")
    d.add_argument("--cloud", choices=[c.value for c in Cloud], help="force cloud (default: auto)")
    d.add_argument("--format", choices=sorted(FORMATS), default="text")
    d.add_argument(
        "--llm",
        action="store_true",
        help="add AI analysis (sends REDACTED error text to the Anthropic API)",
    )
    d.add_argument("--model", help="LLM model id (default: env KAGENAGARE_MODEL or built-in)")

    r = sub.add_parser("redact", help="mask secrets/PII in a text file (preview what --llm sends)")
    r.add_argument("file", help="text file or '-' for stdin")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.cmd == "redact":
        try:
            raw = _read(args.file)
        except OSError as exc:
            print(f"error: cannot read input: {exc}", file=sys.stderr)
            return 2
        _write(redact(raw))
        return 0

    try:
        data = json.loads(_read(args.file))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read JSON input: {exc}", file=sys.stderr)
        return 2
    except RecursionError:
        print("error: cannot read JSON input: nesting too deep", file=sys.stderr)
        return 2
    try:
        events = normalize(data, Cloud(args.cloud) if args.cloud else None)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    diagnoses = [diagnose(e) for e in events]
    if args.llm:
        for dx in diagnoses:
            try:
                dx.ai_analysis = analyze(dx, model=args.model)
                dx.source = "rules+llm"
            except LLMError as exc:
                print(f"warning: {exc}", file=sys.stderr)
    _write(FORMATS[args.format](diagnoses) + "\n")
    return 1 if diagnoses else 0  # non-zero when failures were found (CI-friendly)


if __name__ == "__main__":
    raise SystemExit(main())
