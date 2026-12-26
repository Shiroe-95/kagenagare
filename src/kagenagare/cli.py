"""Command line interface: ``kagenagare diagnose|redact|ui|mcp``."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .classify import diagnose
from .connectors import normalize
from .i18n import localize
from .llm import LLMError, analyze
from .models import Cloud
from .redact import redact
from .report import FORMATS


def _decode(raw: bytes) -> str:
    """Decode input bytes. Windows PowerShell 5.1 writes ``> file`` as UTF-16, so honour its BOM;
    otherwise UTF-8 (BOM tolerated). Undecodable bytes are replaced, never fatal."""
    # UTF-32 LE shares the UTF-16 LE prefix, so check it first.
    if raw.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        return raw.decode("utf-32", errors="replace")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace")
    return raw.decode("utf-8-sig", errors="replace")


def _read(path: str) -> str:
    """Read input text from a file or stdin (``-``)."""
    if path == "-":
        buf = getattr(sys.stdin, "buffer", None)
        if buf is not None:
            return _decode(buf.read())
        return sys.stdin.read().removeprefix("\ufeff")
    with open(path, "rb") as fh:
        return _decode(fh.read())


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
    d.add_argument("--lang", choices=["en", "es"], default="en", help="language of explanations")
    d.add_argument(
        "--llm",
        action="store_true",
        help="add AI analysis (sends REDACTED error text to the Anthropic API)",
    )
    d.add_argument("--model", help="LLM model id (default: env KAGENAGARE_MODEL or built-in)")

    u = sub.add_parser("ui", help="open the local, offline web interface in your browser")
    u.add_argument("--port", type=int, default=8765, help="port on 127.0.0.1 (default 8765)")
    u.add_argument("--no-open", action="store_true", help="do not open the browser automatically")

    sub.add_parser("mcp", help="run an MCP server on stdin/stdout for AI assistants (offline)")

    r = sub.add_parser("redact", help="mask secrets/PII in a text file (preview what --llm sends)")
    r.add_argument("file", help="text file or '-' for stdin")
    return p


def _force_utf8() -> None:
    """Windows consoles/pipes default to cp1252, which cannot print 影流."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    _force_utf8()
    args = _build_parser().parse_args(argv)

    if args.cmd == "ui":
        from .ui import run  # lazy: keeps CLI start-up fast

        return run(port=args.port, open_browser=not args.no_open)

    if args.cmd == "mcp":
        from .mcp import serve  # lazy: keeps CLI start-up fast

        return serve()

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
    _write(FORMATS[args.format](localize(diagnoses, args.lang), args.lang) + "\n")
    return 1 if diagnoses else 0  # non-zero when failures were found (CI-friendly)


if __name__ == "__main__":
    raise SystemExit(main())
