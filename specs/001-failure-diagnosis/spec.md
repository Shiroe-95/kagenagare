# Feature Specification: Cross-Cloud Pipeline Failure Diagnosis

**Feature Branch**: `001-failure-diagnosis`
**Created**: 2026-12-08
**Status**: Implemented (retroactive spec; v0.1.0 scaffold)
**Input**: Data engineers lose hours triaging failed pipeline runs across AWS, Azure and
GCP, each with different error formats. There is no open, cloud-neutral, read-only
tool that normalises these failures and explains them in plain language.

## User Scenarios & Testing

### User Story 1 - Diagnose a failed run from a file (Priority: P1)

A data engineer exports run details with their cloud CLI and gets a plain-language
diagnosis: category, likely causes, what to do next, and the evidence.

**Why this priority**: it is the whole product value and works fully offline.

**Independent Test**: `kagenagare diagnose tests/fixtures/aws_glue_failed.json` prints a
`permission_denied` diagnosis and exits with code 1.

**Acceptance Scenarios**:
1. **Given** a Glue export with one failed and one succeeded run, **When** diagnosed,
   **Then** only the failed run is reported.
2. **Given** an Azure Data Factory export with a missing-column error, **Then** the
   category is `schema_mismatch`.
3. **Given** a Dataflow job with a quota error in its messages, **Then** the category is
   `throttling_or_quota`.
4. **Given** JSON from an unknown source, **Then** exit code 2 with a message naming the
   supported commands.

### User Story 2 - Nothing sensitive is ever shown or sent (Priority: P1)

**Independent Test**: access keys, emails, IPs, tokens, connection strings and private
keys in error text never appear in any output format or in the LLM prompt.

**Acceptance Scenarios**:
1. **Given** an error containing an AWS key id and an email, **When** rendered as text,
   Markdown or JSON, **Then** neither appears.
2. **Given** `--llm`, **Then** the prompt is built from redacted text only and the API key
   never appears in output or errors.

### User Story 3 - Use it without the terminal (Priority: P2)

A less technical user runs `kagenagare ui`, drops the JSON file into a translucent glass
interface and reads the result as cards.

**Independent Test**: start the UI, POST a fixture to `/api/diagnose`, receive redacted JSON.

**Acceptance Scenarios**:
1. **Given** the UI is running, **Then** it listens on 127.0.0.1 only and rejects foreign
   Host and Origin headers.
2. **Given** a log line containing HTML, **Then** it is displayed as text, never as markup.
3. **Given** the user moves the Transparency slider or the OS requests reduced
   transparency or more contrast, **Then** the material adapts and text stays legible.

### Edge Cases
- Empty file, BOM, non-UTF-8 bytes, huge messages, wrong types inside valid JSON.
- Several categories matching one message: lower confidence, list competing categories.
- Pipeline and activity names may be sensitive: they must be redacted before `--llm`.

## Requirements

### Functional Requirements
- **FR-001**: Normalise failed runs from AWS Glue, Azure Data Factory and GCP Dataflow
  into one cloud-neutral model.
- **FR-002**: Classify failures with an offline rule engine into the defined categories
  with confidence and cited evidence.
- **FR-003**: Output as text, Markdown, JSON, a self-contained HTML report and JUnit XML; exit 1 when failures are found, 2 on bad input.
- **FR-004**: Redact secrets and PII in every output and in any LLM prompt.
- **FR-005**: Optional `--llm` analysis, opt-in, redacted input only, provider configurable.
- **FR-006**: Local UI (`kagenagare ui`) reusing the same engine, loopback only, strict CSP,
  EN/ES interface text, light/dark and a user-controlled transparency slider.
- **FR-007**: Work with zero runtime dependencies on Python >= 3.11 (Linux, macOS, Windows).

### Key Entities
- **FailureEvent**: cloud, service, pipeline, run id, status, message, error code, start time.
- **Diagnosis**: event, category, confidence, summary, causes, actions, evidence, source.

## Success Criteria
- **SC-001**: a new user gets a diagnosis from a sample file in under one minute.
- **SC-002**: zero secrets from the redaction test corpus reach any output or prompt.
- **SC-003**: full test suite and linter pass on Linux and Windows, Python 3.11-3.14.

## Assumptions and Open Items
- Live cloud connectors, an MCP server and PyPI publication are out of scope for v0.1.0.
- Causes and actions are written in English and translated to Spanish on request (`--lang es`, UI).
- Known gap: pipeline and activity names are sent unmasked with `--llm`; this is documented in the README.
- The `az` and `gcloud` export commands were checked against the real CLIs' help and argument
  parsing (docs/research.md), but never run against a live account.
