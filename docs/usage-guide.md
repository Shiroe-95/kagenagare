# Usage guide

[English](usage-guide.md) · [Español](guia-de-uso.md)

A step-by-step guide, from zero to a diagnosis. No cloud knowledge beyond "I have a pipeline that failed" is assumed.

## 1. What you need

- **Python 3.11 or newer** (`python --version` to check).
- **The command-line tool of your cloud**, already signed in, for whichever cloud your pipeline runs on:
  AWS CLI (`aws`), Azure CLI (`az`, with `az login`) or Google Cloud CLI (`gcloud`). Kagenagare itself never signs in to your cloud.
- Permission to **read** pipeline runs. Nothing is modified.

## 2. Install (once)

```bash
uv tool install git+https://github.com/Shiroe-95/kagenagare
# or: pipx install git+https://github.com/Shiroe-95/kagenagare
kagenagare --version
```

## 3. Easiest way: the web page

```bash
kagenagare ui
```

Your browser opens a page served from your own computer. Then:

1. **Pick your cloud** (AWS, Azure or Google Cloud).
2. **Fill in the fields** (job or factory name, region, and so on). The page builds the exact command for you. Orange placeholders mean something is still missing; *Copy* stays disabled until it is complete.
3. **Run the command** in your terminal. It saves a file (`runs.json` or `job.json`).
4. **Drop that file** on the page, or paste its contents.

You get a card per failed run. Read **"What to do now"** first. Open *Why this probably happened* for the reasoning and *Technical details* for the evidence (secrets already hidden). Use the gear icon for language (English/Español), theme and transparency. Press `Ctrl+C` in the terminal to stop the page.

Want to see it before using real data? Open `http://127.0.0.1:8765/#demo-aws` (or `#demo-azure`, `#demo-gcp`).

## 4. Command-line way

Fetch the data with your cloud CLI, then diagnose it.

**AWS Glue**

```bash
aws glue get-job-runs --job-name my-job --max-items 50 > runs.json
kagenagare diagnose runs.json
```

**Azure Data Factory** (needs the `datafactory` extension: `az extension add --name datafactory`)

```bash
az datafactory pipeline-run query-by-factory --factory-name my-factory --resource-group my-group \
  --last-updated-after 2026-12-01T00:00:00Z --last-updated-before 2026-12-08T00:00:00Z \
  --filters operand=Status operator=Equals values=Failed > runs.json
kagenagare diagnose runs.json
```

For the exact error of one failed run, use `az datafactory activity-run query-by-pipeline-run ... --run-id <run-id>` and diagnose that file.

**Google Cloud Dataflow** (the error text lives in a separate API)

```bash
curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://dataflow.googleapis.com/v1b3/projects/MY_PROJECT/locations/us-central1/jobs/MY_JOB_ID/messages?minimumImportance=JOB_MESSAGE_ERROR" > messages.json
kagenagare diagnose messages.json
```

Without the messages, `gcloud dataflow jobs describe MY_JOB_ID --region us-central1 --format=json` only gives the job state, and the diagnosis will be `unknown`.

You can also pipe instead of saving a file: `aws glue get-job-runs --job-name my-job | kagenagare diagnose -`.

> **Windows PowerShell 5.1:** `> file` saves UTF-16. Kagenagare detects and reads it, so you do not need to convert anything.

## 5. Reading a result

```text
[GCP/dataflow] stream-enrich  run=2026-12-01_00_00_00-123  JOB_STATE_FAILED
  category : throttling_or_quota (90%, rules)
  summary  : GCP dataflow 'stream-enrich' failed: throttling_or_quota.
  cause    : API, storage or service quota was exceeded (burst or concurrency).
  action   : Add exponential backoff with jitter on the calling step.
  action   : Stagger schedules / lower parallelism; request a quota increase if sustained.
```

- **category**: the kind of problem, in one vocabulary across clouds (see the table in the README).
- **90%**: how well the error text matched a rule. It is a heuristic, **not a probability**. Low numbers (and `unknown`) mean "read the full logs yourself".
- **cause**: the likely reasons. **action**: what to check or do next, in order.
- `--format markdown` adds the matched evidence, ready to paste in a ticket; `--format json` is for scripts.

## 6. Download a report

In the web page, press **Report (HTML)**, **Markdown**, **JSON** or **JUnit (CI)** under the summary. On the command line:

```bash
kagenagare diagnose runs.json --format html --lang en > report.html
```

Open `report.html` in your browser: it is a single file with a summary table and one card per failed run (what it means in simple terms, what to do now as numbered steps, why it probably happened, and links to the official documentation with the address printed). Press **Ctrl+P** and choose *Save as PDF* for a PDF; the print layout is plain black on white so it stays legible on paper and for OCR. Use `--lang es` for Spanish.

## 7. Exit codes

`0` nothing failed · `1` failures found and diagnosed · `2` bad input (unreadable file, invalid JSON, cloud not detected). Use `--cloud aws|azure|gcp` if detection fails.

## 8. Privacy in one minute

- Nothing leaves your computer by default; Kagenagare never calls a cloud API.
- Secrets, emails, IPs and account IDs are masked in every output. Preview with `kagenagare redact file.txt`.
- `--llm` is optional and sends **only masked error text** (plus cloud, service, pipeline name and status, which are not masked) to the Anthropic API, using your `ANTHROPIC_API_KEY`. If pipeline names are sensitive, do not use it.
- Masking is pattern-based and not perfect; check before sharing a report outside your organisation.

## 9. When something goes wrong

| Message or symptom | What to do |
| --- | --- |
| `Could not detect the cloud from the input` | The JSON is not from one of the supported commands. Add `--cloud aws`, `azure` or `gcp`, or re-export with the commands above. |
| `cannot read JSON input` | The file is empty or not JSON (often a login error saved into the file). Open it and check. |
| Result is `unknown` | The error text did not match any rule, or the file had no error text (typical for a Dataflow job described without messages). Read the full logs or try `--llm`. |
| "No failed runs found" | The file has runs, but none in a failed state. Check the time window or job name. |
| The page does not open | Run `kagenagare ui --no-open` and open the address it prints. Use `--port` if 8765 is taken. |
| Copy button does nothing | Your browser blocked the clipboard; the page then shows "Press Ctrl+C" with the command selected. |

## 10. Automating it

See [integrations.md](integrations.md) for Azure DevOps and GitHub Actions examples. Sources for every command: [research.md](research.md).
