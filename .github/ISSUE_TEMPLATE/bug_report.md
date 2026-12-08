---
name: Bug report
about: Something does not work as documented (wrong category, crash, parsing problem)
title: "fix: "
labels: bug
assignees: ""
---

<!--
SECURITY: if a secret or personal data appears unmasked in the output, or is sent by
--llm, do NOT file it here. Report it privately as described in SECURITY.md.

Never paste real credentials, account IDs, emails or internal hostnames. Replace them
with synthetic values before submitting.
-->

## What happened

<!-- A clear description of the problem. -->

## Expected behaviour

<!-- What you expected Kagenagare to do. -->

## How to reproduce

Command:

```bash
kagenagare diagnose input.json --format text
```

Minimal, **sanitised** input JSON:

```json

```

Actual output (and exit code):

```text

```

## Environment

- Kagenagare version (`kagenagare --version`):
- Install method (uv tool / pipx / uv run from clone):
- Python version:
- OS:
- Cloud and service (AWS Glue / Azure Data Factory / GCP Dataflow):
- CLI command used to produce the input:
- Used `--llm`? (yes / no)

## Additional context

<!-- Anything else that helps: related errors, what you already tried. -->
