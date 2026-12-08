# Kagenagare Constitution

## Core Principles

### I. Simple to Use, Simple to Understand (NON-NEGOTIABLE)
A first-time user must reach a useful result in under a minute with no setup beyond
installing. Output uses plain language first and technical detail second. Every
feature is judged by: "could someone understand this without reading the docs?"
Any UI must stay transparent in the literal sense (honest about what it does and
what it sends) and visually translucent in the Liquid Glass spirit: the user controls
the transparency, and legibility always wins over decoration.

### II. Read-Only by Design
Kagenagare observes and explains; it never mutates cloud resources. No feature may
create, modify, delete, retry or restart anything in a customer's cloud account.

### III. Privacy First, Redact Before Anything Leaves
Secrets and personal data are redacted before display, logging or any network call.
The offline rule engine is the default; AI analysis is opt-in and receives only
redacted text. The local UI listens on loopback only and makes no outbound calls.
Every claim about what is redacted or sent must be true and tested.

### IV. Zero Runtime Dependencies
The runtime uses the Python standard library only. New runtime dependencies need a
written justification and maintainer approval. Dev tooling is limited to uv, ruff
and pytest. Fewer moving parts is a feature: it is the easiest stack to maintain.

### V. Evidence Over Assertion (Test-First for Behaviour)
Behaviour changes start with a failing test. Diagnoses cite the evidence that
triggered them and state confidence honestly; unknown stays "unknown". Docs never
describe features that do not exist; roadmap items are labelled as such.

### VI. Cloud-Neutral Core
Cloud specifics live only in `connectors/`. The model, rules, redaction and reports
are cloud-neutral so adding a cloud or service never touches the core.

## Constraints

- Python >= 3.11, supported on Linux, macOS and Windows; non-ASCII output must not
  crash on any console encoding.
- License: Apache-2.0. Copyright: Wilson Vargas Martínez.
- The public repository carries no tool-specific or agent-specific artefacts.
- Accessibility is required for UI: keyboard operable, respects reduced motion,
  reduced transparency and increased contrast, no content injected as markup.

## Development Workflow

- Specification-driven: non-trivial work starts as a spec under `specs/NNN-name/`
  (spec, plan, tasks) before implementation.
- Small branches, one concern each, merged through pull requests with passing CI
  (ruff + pytest on Linux and Windows, Python 3.11-3.14).
- Conventional Commits. Security-relevant changes (redaction, server, LLM prompt)
  require an adversarial test of the failure mode, not only the happy path.

## Governance

This constitution supersedes other practices. Amendments are made by pull request
with a version bump and a note on migration impact. Reviews must verify compliance;
complexity must be justified against Principle I and IV.

**Version**: 1.0.0 | **Ratified**: 2026-12-08 | **Last Amended**: 2026-12-08
