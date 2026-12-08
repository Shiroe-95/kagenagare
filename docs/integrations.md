# Running Kagenagare automatically (CI/CD)

Kagenagare is a plain command-line tool that reads JSON from a file or stdin and uses exit codes, so it fits in any pipeline. It never calls a cloud API itself: your pipeline fetches the run data with its own cloud login, then hands it to Kagenagare.

| Exit code | Meaning | Typical pipeline action |
| --- | --- | --- |
| `0` | No failed runs found | Pass |
| `1` | Failed runs found and diagnosed | Publish the report; fail or warn, your choice |
| `2` | Bad input (unreadable file, invalid JSON, cloud not detected) | Fail the step: the check itself is broken |

> **Status of these examples.** The Kagenagare side (commands, exit codes, markdown report) was run locally. The pipeline YAML below was written from the vendors' documentation and **has not been run on a live Azure DevOps or GitHub account**. Treat it as a starting point and test it on a non-production pipeline first.

## Azure DevOps Pipelines (scheduled check of Data Factory)

```yaml
# azure-pipelines.yml: every morning, look for failed Data Factory runs from the last day
trigger: none
schedules:
  - cron: "0 7 * * *"
    displayName: Daily failed-run check
    branches: { include: [main] }
    always: true

pool: { vmImage: ubuntu-latest }

steps:
  - task: UsePythonVersion@0
    inputs: { versionSpec: "3.12" }

  - script: python -m pip install "git+https://github.com/Shiroe-95/kagenagare"
    displayName: Install Kagenagare

  - task: AzureCLI@2
    displayName: Fetch failed runs and diagnose
    inputs:
      azureSubscription: "<your service connection>"   # read-only access is enough
      scriptType: bash
      scriptLocation: inlineScript
      inlineScript: |
        az extension add --name datafactory --only-show-errors
        az datafactory pipeline-run query-by-factory \
          --factory-name "<factory>" --resource-group "<resource group>" \
          --last-updated-after  "$(date -u -d '-1 day' +%Y-%m-%dT%H:%M:%SZ)" \
          --last-updated-before "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
          --filters operand=Status operator=Equals values=Failed > runs.json
        set +e
        kagenagare diagnose runs.json --format markdown > report.md
        rc=$?
        set -e
        echo "##vso[task.uploadsummary]$(pwd)/report.md"      # shows the report on the run page
        if [ "$rc" -eq 1 ]; then echo "##vso[task.logissue type=warning]Failed Data Factory runs found"; fi
        if [ "$rc" -eq 2 ]; then exit 2; fi

  - publish: report.md
    artifact: kagenagare-report
    condition: always()
```

Notes:

- Give the service connection the **least access that can read pipeline runs** (for example the built-in *Reader* role on the factory). Confirm in your tenant; role needs can differ.
- The report is already redacted (keys, tokens, emails, IPs, account IDs are masked), which makes it safer to attach to a run. It is best-effort pattern matching: review before sharing outside your organisation.
- To make the run **fail** when failures are found, replace the warning line with `exit 1`.

## GitHub Actions

```yaml
name: Pipeline failure check
on:
  schedule: [{ cron: "0 7 * * *" }]
  workflow_dispatch:

permissions:
  id-token: write   # OIDC login to the cloud, no stored secrets
  contents: read

jobs:
  diagnose:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-python@v6
        with: { python-version: "3.12" }
      - run: python -m pip install "git+https://github.com/Shiroe-95/kagenagare"

      # Azure example; for AWS use aws-actions/configure-aws-credentials instead
      - uses: azure/login@v3
        with:
          client-id: ${{ secrets.AZURE_CLIENT_ID }}
          tenant-id: ${{ secrets.AZURE_TENANT_ID }}
          subscription-id: ${{ secrets.AZURE_SUBSCRIPTION_ID }}

      - name: Fetch and diagnose
        run: |
          az extension add --name datafactory --only-show-errors
          az datafactory pipeline-run query-by-factory \
            --factory-name "<factory>" --resource-group "<resource group>" \
            --last-updated-after  "$(date -u -d '-1 day' +%Y-%m-%dT%H:%M:%SZ)" \
            --last-updated-before "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
            --filters operand=Status operator=Equals values=Failed > runs.json
          set +e; kagenagare diagnose runs.json --format markdown > report.md; rc=$?; set -e
          cat report.md >> "$GITHUB_STEP_SUMMARY"
          [ "$rc" -ne 2 ] || exit 2
```

Action versions change; pin them to the current release (ideally by commit SHA) when you adopt this.

## Other tools

Any runner works the same way: fetch the JSON with the cloud CLI, run `kagenagare diagnose FILE` (or pipe into `kagenagare diagnose -`), and act on the exit code. For AWS Glue, `aws glue get-job-runs --job-name <job> --max-items 50`; for Dataflow, see the README for the `jobMessages` call.

## Ideas, not built yet

- A ready-made GitHub Action and an Azure DevOps task that wrap the steps above.
- SARIF or JUnit output for native test/alert panels.
- Posting the report to a chat or ticket system.

If one of these matters to you, open an issue describing your pipeline.
