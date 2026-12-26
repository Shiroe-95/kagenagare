# Feature: MCP server

## Problem

Engineers increasingly debug with an AI assistant. Today they paste raw logs into the chat,
which exposes secrets, or run the CLI by hand and paste the report.

## User story

As a data engineer, I register `kagenagare mcp` in my assistant and ask "why did this run
fail?"; the assistant gets a redacted, structured diagnosis.

## Requirements

- One read-only tool, `diagnose_pipeline_failure(path | content, cloud?, lang?)`, returning the
  same redacted report as `--format json`.
- stdio only (no socket), standard library only, no network calls, no `--llm`.
- MCP 2026-07-28 (per-request `_meta`, `server/discover`) and the legacy `initialize` handshake.

## Security

- `path` reads only regular files up to 10 MiB, and content that is not recognised cloud JSON
  is never echoed back.
- Everything returned, including error messages, passes through the redactor.
- A malformed message gets a JSON-RPC error and does not end the session.

## Out of scope

Live cloud connectors, HTTP transport, resources and prompts.

## Plan and tasks

- [x] Tests in `tests/test_mcp.py` for both protocol eras and the failure modes
- [x] `src/kagenagare/mcp.py` and the `mcp` subcommand
- [x] README (EN/ES), CONTRIBUTING, CHANGELOG
