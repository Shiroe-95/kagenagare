# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- CLI accepts BOM-marked UTF-32 (LE/BE) input from files or stdin for diagnose and redact.
- MCP server (`kagenagare mcp`, stdio) with one read-only, offline tool, `diagnose_pipeline_failure`; supports MCP 2026-07-28 and the older `initialize` handshake.
- Plain-language "in simple terms" explanation and official-documentation links on every diagnosis (`explanation`, `references`).
- Styled, self-contained, print/OCR-friendly HTML report (`--format html`), JUnit XML (`--format junit`) and `--lang es`.
- Report downloads in the web UI; reusable GitHub Action (`action.yml`) with a smoke test; Azure Pipelines step template.
- `docs/`: research and sources, usage guide, CI integrations (EN/ES).
- Local web UI (`kagenagare ui`): guided command builder for AWS, Azure and GCP, EN/ES, light/dark.
- GCP Dataflow: reads the REST `jobMessages` response; CLI reads UTF-16 input (Windows PowerShell 5.1).
- Bilingual README and CONTRIBUTING, banner, logo, `.editorconfig`.
- README with install, usage, input, output, exit code, category and privacy documentation.
- Contributing guide, Code of Conduct (Contributor Covenant 2.1), security policy and
  changelog.
- GitHub issue templates and pull request template.

## [0.1.0] - 2026-12-08

### Added

- `kagenagare diagnose` command: reads cloud CLI JSON from a file or stdin, keeps only failed
  runs and classifies each one.
- Connectors (pure JSON normalizers, no cloud API calls) for:
  - AWS Glue (`get-job-runs` / `get-job-run` output)
  - Azure Data Factory pipeline runs and activity runs
  - GCP Dataflow jobs, with an optional `messages` list for error text
- Automatic cloud detection from the JSON shape, with a `--cloud` override.
- Offline rule-based classifier with categories `permission_denied`, `out_of_memory`,
  `schema_mismatch`, `timeout`, `throttling_or_quota`, `network_or_connectivity`,
  `missing_resource`, `data_quality`, `configuration_error` and `unknown`.
- Report formats `text`, `markdown` and `json`, all redacted before printing.
- Secret and PII redaction (keys, tokens, connection-string secrets, signed-URL parameters,
  AWS account IDs in ARNs, emails, IPv4 addresses, Azure subscription IDs).
- `kagenagare redact` command to preview redaction on any text.
- Optional `--llm` analysis that sends only redacted error text plus run metadata (cloud,
  service, pipeline and activity names, status, rule category) to the Anthropic Messages API; model configurable with `--model` or `KAGENAGARE_MODEL`.
- CI-friendly exit codes: `0` no failures, `1` failures found, `2` input error.

[Unreleased]: https://github.com/Shiroe-95/kagenagare/commits/main
