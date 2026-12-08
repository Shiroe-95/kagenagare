# Research and sources

[English](research.md) · [Español](investigacion.md)

Every command, status list and privacy decision in Kagenagare maps to a public source. This page lists them, says how each was checked, and is honest about what was **not** verified. Checked on 2026-12-08.

## 1. Where the failure data comes from

| What Kagenagare reads | What the source says | Source | How we checked |
| --- | --- | --- | --- |
| AWS Glue `get-job-runs` output (`JobRuns`, `JobRunState`, `ErrorMessage`, `ErrorCode`) | The call returns job runs newest first, is paginated, and accepts `--max-items`. Fields are defined by the `JobRun` structure. | [CLI reference](https://docs.aws.amazon.com/cli/latest/reference/glue/get-job-runs.html), [JobRun API](https://docs.aws.amazon.com/glue/latest/webapi/API_JobRun.html) | Flags confirmed against the real AWS CLI v2.34 help on a local machine. |
| Glue states treated as failure (`FAILED`, `ERROR`, `TIMEOUT`, `STOPPED`, `EXPIRED`) | Terminal run states are listed in the Glue documentation. | [Job run statuses](https://docs.aws.amazon.com/glue/latest/dg/job-run-statuses.html) | Documentation only. |
| Azure Data Factory pipeline runs, filtered to `Failed` | `query-by-factory` takes `--last-updated-after/before` and `--filters operand=Status operator=Equals values=Failed`. | [az datafactory pipeline-run](https://learn.microsoft.com/en-us/cli/azure/datafactory/pipeline-run), [REST: query by factory](https://learn.microsoft.com/en-us/rest/api/datafactory/pipeline-runs/query-by-factory) | Checked against the real Azure CLI 2.94.1 with the `datafactory` extension: `--help` lists these options and the full command is accepted by the argument parser (it then stops at "Please run 'az login'"). Never run against a real factory. |
| ADF activity-level error text | `activity-run query-by-pipeline-run --run-id` returns activity runs with `error.errorCode` and `error.message`. | [az datafactory activity-run](https://learn.microsoft.com/en-us/cli/azure/datafactory/activity-run), [Monitor programmatically](https://learn.microsoft.com/en-us/azure/data-factory/monitor-programmatically) | Documentation only. |
| GCP Dataflow job state | `gcloud dataflow jobs describe JOB --region R --format=json` returns the job (`currentState`, ...). | [gcloud reference](https://docs.cloud.google.com/sdk/gcloud/reference/dataflow/jobs/describe), [Job / JobState](https://cloud.google.com/dataflow/docs/reference/rest/v1b3/projects.jobs) | Checked against the real Google Cloud CLI 595.0.0: `describe JOB_ID --region --full` exist and the command is accepted (it then stops for lack of a project). Never run against a real job. |
| GCP Dataflow error text | Messages are not part of the job description. They come from the REST `jobs.messages.list` method as `jobMessages[]` with `messageText` and `messageImportance` (`JOB_MESSAGE_ERROR`, ...). | [jobs.messages.list](https://cloud.google.com/dataflow/docs/reference/rest/v1b3/projects.locations.jobs.messages/list) | The same `gcloud` has no `dataflow logs` command, which is why the REST method is used. Documentation and unit tests with that shape; **never run against a real job**. |

### Plain-language guidance and documentation links

Each diagnosis carries a short explanation and up to two official pages per cloud (24 distinct pages: AWS Glue developer guide, Microsoft Learn Data Factory, Google Cloud Dataflow). All 24 URLs were requested on 2026-12-08 and answered `200`. The explanations are **our own wording**, written to be simpler than the vendor pages; they are not quotations and not official advice. Which page is shown for which category is our editorial choice, not a vendor mapping.

## 2. Privacy and safety decisions

| Decision | Rationale | Source |
| --- | --- | --- |
| Mask secrets and personal data in every output, not only in `--llm` | Logs routinely contain secrets and personal data; recording them is a recognised weakness (CWE-532) and logging guidance says to exclude or mask them. | [CWE-532](https://cwe.mitre.org/data/definitions/532.html), [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) |
| Local web UI without inline scripts or styles, no external resources, `default-src 'none'` | A strict Content Security Policy limits what injected content can do. | [MDN: CSP](https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP) |
| Trusted publishing to PyPI instead of a stored token | Short-lived OIDC credentials avoid long-lived secrets in CI. | [PyPI trusted publishers](https://docs.pypi.org/trusted-publishers/) |

The Host/Origin checks and loopback-only binding of the web UI are our own hardening choices and are covered by tests (`tests/test_ui.py`); we do not cite a source for them.

## 3. Project conventions

| Choice | Source |
| --- | --- |
| Apache-2.0 license | [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) |
| Changelog format | [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/) |
| Spec-driven specification in `specs/` and `.specify/memory/` | [GitHub Spec Kit](https://github.com/github/spec-kit) |
| Python packaging and lock file | [uv](https://docs.astral.sh/uv/) |

## 4. Known limits of this research

- The classifier categories and their regular expressions come from our own reading of common error wording on the three clouds. They are a heuristic, not a published taxonomy, and confidence is not a probability.
- All three commands were checked against the real CLIs' help and argument parsing, but none was run against a real account, so real output shapes were not observed.
- Dataflow error messages via `jobMessages` are untested against a live job.
- ADF `Canceling` is treated as a failure; its exact semantics are not confirmed.

Found a wrong or outdated source? Open an issue.
