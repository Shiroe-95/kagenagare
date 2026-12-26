<div align="center">

**English** · [Español](README.es.md)

<img src="assets/banner.svg" alt="Failed pipeline runs from three clouds flow into one diagnosis" width="100%">

# Kagenagare 影流

**Why did my data pipeline fail?**

Kagenagare reads the failure data that AWS, Azure and Google Cloud already give you and says, in plain words, what probably went wrong and what to check first.

[![CI](https://github.com/Shiroe-95/kagenagare/actions/workflows/ci.yml/badge.svg)](https://github.com/Shiroe-95/kagenagare/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Python >= 3.11](https://img.shields.io/badge/python-%3E%3D3.11-3776AB)
![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen)
![Cloud calls: 0](https://img.shields.io/badge/cloud%20calls-0-brightgreen)

[In 30 seconds](#in-30-seconds) · [Usage guide](docs/usage-guide.md) · [The problem](#the-problem) · [The local web UI](#the-local-web-ui) · [Install](#install) · [Quick start](#quick-start) · [Usage](#usage) · [Privacy](#privacy-model) · [Sources](#research-and-sources) · [Roadmap](#roadmap)

</div>

---

## In 30 seconds

A data pipeline is a scheduled job that moves and reshapes data. AWS Glue, Azure Data Factory and Google Dataflow run a lot of them. When one fails you get an error that only makes sense if you already know that cloud's vocabulary, and the same problem is worded differently on each cloud.

Kagenagare takes the failure data, puts the problem in one common set of categories, lists the likely causes, and gives you a short list of things to check with links to the official docs. It runs on your computer, it only reads, and it never needs access to your cloud account: you run your cloud's own CLI and hand it the file.

In practice you pick your cloud, fill in a few fields, copy the command the page builds, run it in your terminal, and drop the file it creates onto the page. Nothing is sent anywhere unless you switch on the optional AI mode, and then only text with secrets already masked.

It is meant for people who run pipelines on more than one cloud, or who inherit a broken pipeline on a cloud they don't know.

The name 影流 (*kage-nagare*) means roughly "shadow flow": the part of a data flow you only notice when it breaks.

## The problem

An AWS `AccessDeniedException`, an Azure `AuthorizationFailed` and a GCP `PERMISSION_DENIED` are the same kind of failure. Each provider's tools only explain their own service in their own words, so teams with several clouds end up translating by hand.

I couldn't find a small, open, vendor-neutral tool that takes failed runs from several clouds and sorts them into one vocabulary. This is an attempt at one: one command, one set of categories, one report format, wherever the pipeline ran.

| | Cloud consoles | Kagenagare |
| --- | --- | --- |
| Covers AWS, Azure and GCP | One each | Yes |
| Same wording for the same problem | No | Yes |
| Needs access to your cloud account | Yes | No, you export the data |
| Works offline | No | Yes |
| Install | n/a | No dependencies |

## The local web UI

If you'd rather click than type:

```bash
kagenagare ui
```

A page opens on your own computer (`127.0.0.1` only, nothing leaves it) and walks you through three steps: pick your cloud, fill in a few fields and copy the command it builds, then drop the file that command produces. Results start with "what to do now"; the reasoning and technical details are folded away. It speaks English and Spanish, has light and dark themes, and the glass transparency is adjustable. To try it without any cloud data, add `#demo-aws`, `#demo-azure` or `#demo-gcp` to the page address.

## Install

> New here? Follow the step-by-step [usage guide](docs/usage-guide.md).

Kagenagare is not on PyPI yet. Install it straight from GitHub (Python 3.11 or newer):

```bash
# with uv
uv tool install git+https://github.com/Shiroe-95/kagenagare

# or with pipx
pipx install git+https://github.com/Shiroe-95/kagenagare
```

Or run it from a clone without installing anything globally:

```bash
git clone https://github.com/Shiroe-95/kagenagare
cd kagenagare
uv run kagenagare --version
```

## Quick start

The repository ships three sample inputs in `tests/fixtures/`, one per cloud. From a clone:

```bash
uv run kagenagare diagnose tests/fixtures/aws_glue_failed.json
uv run kagenagare diagnose tests/fixtures/azure_adf_failed.json --format markdown
uv run kagenagare diagnose tests/fixtures/gcp_dataflow_failed.json --format json
```

Output for the AWS Glue sample (two of its three runs failed; the succeeded run is skipped):

```text
[AWS/glue] orders-etl  run=jr_111  FAILED
  category : permission_denied (90%, rules)
  summary  : AWS glue 'orders-etl' failed: permission_denied.
  cause    : The run identity lacks permission on a resource it touches (bucket, table, key, secret).
  cause    : A role, policy, RBAC assignment or service-account binding changed or expired.
  action   : Identify the principal that ran the job and the exact resource/action denied.
  action   : Grant least-privilege access (or fix the trust/assume-role chain) and re-run.
  action   : Check recent IAM / RBAC / org-policy changes in the audit log.

[AWS/glue] events-etl  run=jr_113  FAILED
  category : out_of_memory (90%, rules)
  summary  : AWS glue 'events-etl' failed: out_of_memory.
  cause    : Executors/workers ran out of memory (skewed partition, large shuffle, collect, wide join).
  action   : Check for data skew and oversized partitions; repartition or salt hot keys.
  action   : Increase worker/executor memory or worker type, or reduce shuffle partition size.
  action   : Avoid collect()/toPandas() on large datasets.
```

The sample error text contains a fake AWS access key ID, an email address and an AWS
account ID; none of them appear in the report.

## Usage

```text
kagenagare diagnose FILE [--cloud {aws,azure,gcp}] [--lang {en,es}]
                         [--format {text,markdown,json,html,junit}]
                         [--llm] [--model MODEL]
kagenagare redact FILE
kagenagare ui [--port PORT] [--no-open]
kagenagare mcp
kagenagare --version
```

- `FILE` is a path, or `-` to read from stdin. UTF-8 with or without a BOM is accepted.
- `--cloud` forces the input format. By default the cloud is detected from the JSON shape.
- `--format` selects the report format (default `text`).
- `ui` starts the local web page (default port 8765) and opens your browser; `--no-open` skips that.
- `--llm` and `--model` enable the optional AI analysis (see [Privacy model](#privacy-model)).

You can pipe a cloud CLI straight into it:

```bash
aws glue get-job-runs --job-name orders-etl | kagenagare diagnose -
```

## Use it from an AI assistant (MCP)

`kagenagare mcp` is a [Model Context Protocol](https://modelcontextprotocol.io/) server over
stdio, so an assistant can ask for a diagnosis itself. Register it with your client, for
example Claude Code:

```bash
claude mcp add kagenagare -- kagenagare mcp
```

Clients configured with a JSON file usually take:

```json
{ "mcpServers": { "kagenagare": { "command": "kagenagare", "args": ["mcp"] } } }
```

It offers one read-only tool, `diagnose_pipeline_failure`, which takes the path of an exported
JSON file (`path`) or the JSON text (`content`), plus optional `cloud` and `lang`. The server
makes no network calls and never uses `--llm`. It returns the same redacted report as
`--format json`, and **your assistant will send that report to its own model provider**.
Prefer `path`: the raw log is then read on your computer and never enters the conversation.
With `content`, the assistant has already seen the raw text.

## Producing the input

Kagenagare does not fetch anything; run the provider CLI yourself with your usual
credentials and pass the JSON output in. These are the shapes the connectors understand.

### AWS Glue

```bash
aws glue get-job-runs --job-name <job> --max-items 50 > glue.json
```

Both `get-job-runs` (a `JobRuns` list) and `get-job-run` (a single `JobRun` object) are
accepted. Runs in state `FAILED`, `ERROR`, `TIMEOUT` or `STOPPED` are diagnosed; the message
comes from `ErrorMessage`.

### Azure Data Factory

```bash
# failed pipeline runs in a time window
az datafactory pipeline-run query-by-factory   --resource-group <rg> --factory-name <factory>   --last-updated-after <ISO-8601 time> --last-updated-before <ISO-8601 time>   --filters operand=Status operator=Equals values=Failed > adf.json

# the exact error of one failed run (activity level)
az datafactory activity-run query-by-pipeline-run   --resource-group <rg> --factory-name <factory> --run-id <run-id>   --last-updated-after <ISO-8601 time> --last-updated-before <ISO-8601 time> > adf.json
```

This needs the `datafactory` extension for the Azure CLI. Flag names can differ between
extension versions, so confirm them with `az datafactory pipeline-run query-by-factory --help`. The connector accepts an object with a `value` list (what the query
commands return), a single run object, or a bare list. Pipeline runs and activity runs (items
with `activityRunId`, as returned by `az datafactory activity-run query-by-pipeline-run`) are
both understood. Status `Failed`, `Cancelled`, `Canceling` or `TimedOut` counts as a failure;
the message comes from `error.message` or `message`.

### GCP Dataflow

```bash
# job state only
gcloud dataflow jobs describe <job-id> --region <region> --format=json > dataflow.json

# error text (Dataflow keeps it in a separate messages API)
curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://dataflow.googleapis.com/v1b3/projects/<project>/locations/<region>/jobs/<job-id>/messages?minimumImportance=JOB_MESSAGE_ERROR" > messages.json
```

A single job object, a list of jobs, or an object with a `jobs` list is accepted. Jobs in
`JOB_STATE_FAILED` or `JOB_STATE_CANCELLED` are diagnosed. The error text comes from the
`jobMessages` response above (only `JOB_MESSAGE_ERROR` entries count), or from a `messages`
list on the job, falling back to `statusMessage`. A job description alone usually has no
error text, so it is reported as `unknown`.

The easiest way to get the exact command for your job is the [local web UI](#the-local-web-ui).

## Output formats

| Format     | Flag                | Contents                                                                  |
| ---------- | ------------------- | ------------------------------------------------------------------------- |
| `text`     | default             | One block per failed run: category, confidence, summary, causes, actions. |
| `markdown` | `--format markdown` | Same, plus the matched evidence; ready to paste into a ticket or PR.      |
| `json`     | `--format json`     | List of objects with `event`, `category`, `confidence`, `summary`, `likely_causes`, `suggested_actions`, `evidence`, `source`, `ai_analysis`, `explanation` and `references`. |
| `html`     | `--format html`     | A styled, self-contained report (no scripts, no external files) built to read on screen, print or scan: summary table, plain-language explanation, numbered steps and official documentation links with the URL printed. Open it and press Ctrl+P to save a PDF. |
| `junit`    | `--format junit`    | JUnit XML, one failed test case per failed run, for Azure DevOps, GitHub, GitLab and other test panels. |

`--lang es` writes the explanations in Spanish in any format. Every failure also carries a short "in simple terms" explanation and links to the relevant official vendor documentation (checked to exist; see [docs/research.md](docs/research.md)). The web UI offers the same reports as one-click downloads.

The [MCP server](#use-it-from-an-ai-assistant-mcp) returns the `json` report.

All formats pass through the redactor before they are printed. `source` is `rules`, or
`rules+llm` when an AI analysis was added for that run.

## Exit codes

| Code | Meaning                                                                                  |
| ---- | ---------------------------------------------------------------------------------------- |
| `0`  | No failed runs found in the input (also the normal result of `kagenagare redact`).        |
| `1`  | At least one failed run was found and diagnosed. Handy for failing a CI step.            |
| `2`  | Input error: unreadable file, invalid JSON, cloud not detected, or invalid arguments.     |

A failed `--llm` call does not change the exit code; it prints a warning on stderr and the
rule-based diagnosis is still reported.

## Categories

Each failure is matched against regular-expression rules over the error code and message.
The highest-weight matching category wins; when several categories match with similar
weight, confidence is lowered and the others are listed as evidence.

| Category                  | Typical signals                                                                 |
| ------------------------- | ------------------------------------------------------------------------------- |
| `permission_denied`       | access denied, unauthorized, forbidden, 403, `AuthorizationFailed`, IAM denied  |
| `out_of_memory`           | `OutOfMemoryError`, Java heap space, container killed for memory, exit code 137 |
| `schema_mismatch`         | column not found / cannot be resolved, type mismatch, incompatible schema       |
| `timeout`                 | timed out, deadline exceeded, heartbeat, stuck                                   |
| `throttling_or_quota`     | throttling, rate exceeded, 429, quota, `RESOURCE_EXHAUSTED`, concurrent limit    |
| `network_or_connectivity` | connection refused/reset, `UnknownHost`, TLS handshake, VPC, private link, socket |
| `missing_resource`        | `NoSuchKey`, `NoSuchBucket`, not found, 404, path or table does not exist       |
| `data_quality`            | null constraint, duplicates, malformed or corrupt records, parse errors         |
| `configuration_error`     | invalid or missing parameter, unsupported, version mismatch, `ModuleNotFound`   |
| `unknown`                 | nothing matched; reported with low confidence (20%)                             |

Confidence is a heuristic between 0 and 1, not a probability. The full rule set lives in
`src/kagenagare/classify.py`.

## Privacy model

Run logs often contain account IDs, keys, connection strings and email addresses.
Kagenagare treats everything it prints or sends as sensitive.

What is redacted (best-effort, regular-expression based, in `src/kagenagare/redact.py`):

- PEM private key blocks, JWTs, bearer tokens
- AWS access key IDs (`AKIA...`, `ASIA...`) and `aws_secret_access_key` / `secret_access_key` values
- `AccountKey=`, `SharedAccessKey=`, `Password=`, `Pwd=`, `client_secret=` values
  (Azure-style connection strings)
- URL query values for `sig`, `sv`, `se`, `token`, `access_token`, `api_key` (SAS URLs, signed URLs)
- GCP API keys (`AIza...`), GitHub tokens (`ghp_...` and similar), `sk-...` style API keys
- The 12-digit account ID inside AWS ARNs (the rest of the ARN is kept)
- Email addresses and IPv4 addresses
- Azure subscription IDs inside `/subscriptions/<guid>` resource paths

Where redaction applies: every report format (`text`, `markdown`, `json`), the evidence
snippets, and the error text sent by `--llm`.

What `--llm` sends. Without `--llm`, nothing leaves your machine. With `--llm`, Kagenagare
makes one HTTPS request per failed run to the Anthropic Messages API (the current provider),
using the `ANTHROPIC_API_KEY` environment variable. Each request contains:

- the cloud, service, pipeline name, run status and activity name (these are not redacted)
- the rule-based category and confidence
- the error code and message, redacted and truncated to 4000 characters

Run IDs, start times and the rest of the input JSON are not sent. The model can be set with
`--model` or the `KAGENAGARE_MODEL` environment variable; otherwise a built-in default is
used. AI output is labelled in the report and should be verified before acting on it.

Preview what would be sent. `kagenagare redact` applies the same redaction to any text
file (or stdin) and prints the result:

```bash
kagenagare redact error.txt
echo "AccountKey=abc123 from 10.1.2.3 role arn:aws:iam::123456789012:role/etl" | kagenagare redact -
# AccountKey=[REDACTED] from [REDACTED_IP] role arn:aws:iam::[ACCOUNT]:role/etl
```

Redaction is pattern-based and cannot recognise every secret format or every piece of
personal data. If your pipeline names themselves are sensitive, or your errors contain
secrets in an unusual format, do not use `--llm`. If you find a secret that gets through,
please report it privately (see [SECURITY.md](SECURITY.md)).

## Running it automatically

Kagenagare uses exit codes and stdin, so it works in a scheduled Azure DevOps pipeline, GitHub Actions or any CI: [docs/integrations.md](docs/integrations.md) (examples written from vendor docs, not yet run on live accounts).

## Research and sources

Every command, status list and privacy decision maps to a public source (AWS, Microsoft Learn, Google Cloud, CWE, OWASP, MDN), with how each was checked and what was not verified: [docs/research.md](docs/research.md).

## Troubleshooting

- `Could not detect the cloud from the input`: the JSON does not match any of the shapes
  above. Pass `--cloud aws|azure|gcp` to force a connector.
- Windows PowerShell 5.1 and `> file`: it saves UTF-16. Kagenagare detects that by its BOM, so no conversion is needed.

## Roadmap

Planned, not implemented yet:

- Live, read-only cloud connectors that fetch failed runs directly with your credentials
- More services and richer rules, contributed by people who run them
- Publishing to PyPI

Ideas and use cases are welcome in [issues](https://github.com/Shiroe-95/kagenagare/issues).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Adding a classifier rule or a connector is a
small, self-contained change. Please also read the [Code of Conduct](CODE_OF_CONDUCT.md).

## License

Copyright 2026 Wilson Vargas Martínez.

Licensed under the [Apache License, Version 2.0](LICENSE). See [NOTICE](NOTICE).
