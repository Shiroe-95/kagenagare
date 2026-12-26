# Contributing to Kagenagare

[English](CONTRIBUTING.md) · [Español](CONTRIBUTING.es.md)

Thanks for your interest. Bug reports, new classifier rules, better redaction patterns,
connectors and documentation fixes are all welcome.

By participating you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md). For security
problems (including redaction bypasses) do not open a public issue; follow
[SECURITY.md](SECURITY.md) instead.

## Ground rules

- Zero runtime dependencies. The package uses only the Python standard library.
  Development tools (pytest, ruff) live in the `dev` dependency group.
- Read-only. Kagenagare never calls a cloud API. Connectors are pure functions over JSON
  that the user already fetched.
- Offline first. Nothing may reach the network unless the user passed `--llm`.
- Redact before output. Any new text that is printed or sent to the LLM must pass through
  `kagenagare.redact.redact`.
- No real data in fixtures. Use synthetic names, IDs and fake secrets only.

## Development setup

You need [uv](https://docs.astral.sh/uv/) and Python 3.11 or newer.

```bash
git clone https://github.com/Shiroe-95/kagenagare
cd kagenagare
uv sync                 # creates .venv and installs the dev group
uv run ruff check .     # lint
uv run pytest           # tests
uv run kagenagare diagnose tests/fixtures/aws_glue_failed.json
```

Please make sure `ruff check` and `pytest` both pass before opening a pull request.

## Project layout

```text
src/kagenagare/
  cli.py          argparse entry point (diagnose, redact, ui, mcp)
  mcp.py          MCP server over stdio
  models.py       Cloud, Category, FailureEvent, Diagnosis
  connectors/     one module per supported service; normalize cloud JSON to FailureEvent
  classify.py     rule engine (RULES) -> Diagnosis
  redact.py       secret / PII masking
  report.py       text, markdown and json renderers
  llm.py          optional AI analysis over redacted text
tests/
  fixtures/       sample CLI output, one file per cloud
  test_kagenagare.py
```

## Adding a classifier rule

Rules live in the `RULES` tuple in `src/kagenagare/classify.py`. Each rule is built with
`_r(category, regex, weight, causes, actions)`:

- `category`: a member of `Category` in `models.py`.
- `regex`: matched case-insensitively against `"<error_code> <message>"`.
- `weight`: base confidence between 0 and 1. The highest-weight matching category wins; on a
  tie, the rule that appears first in `RULES` wins.
- `causes` / `actions`: short, actionable sentences that apply across clouds.

Steps:

1. Extend an existing rule's regex, or add a new `_r(...)` entry if the causes and actions
   differ. Keep patterns specific; a broad pattern can steal matches from other categories.
2. Add a test in `tests/test_kagenagare.py` with a realistic (synthetic) error message that
   asserts the expected category. If you can, also add a negative case that must not
   match.
3. If you add a new `Category`, update the categories table in `README.md`.

## Adding a connector

A connector turns one service's CLI/API JSON into `FailureEvent` objects. Look at
`src/kagenagare/connectors/aws_glue.py` for the smallest example. A connector module exposes:

- `matches(data: object) -> bool`: returns `True` only if the JSON clearly has this
  service's shape. Be strict, because detection is tried in order (AWS, Azure, GCP).
- `parse(data: object) -> list[FailureEvent]`: returns one event per failed run and skips
  successful ones. It must not raise on missing optional fields.

Then:

1. Register the module in `src/kagenagare/connectors/__init__.py` (`detect_cloud` and the
   mapping in `normalize`). Today each `Cloud` maps to exactly one connector; supporting a
   second service on the same cloud needs a change to that dispatch, so please open an issue
   to discuss the design first.
2. Add a fixture in `tests/fixtures/` with at least one failed and one successful run.
3. Add tests for detection, for "only failed runs are returned", and for the expected
   category.
4. Document the CLI command that produces the input in `README.md`. Only list commands and
   flags you have actually run.

## Improving redaction

Patterns live in `_PATTERNS` in `src/kagenagare/redact.py`, applied in order (more specific
first). Add the secret format to the parametrized `test_redact_removes_secret` test. If the
gap you found could leak real secrets, report it privately first (see [SECURITY.md](SECURITY.md)).

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/):

```text
feat(classify): detect Spark executor lost as out_of_memory
fix(redact): mask SAS tokens in lowercase query strings
docs: explain Dataflow message export
test(connectors): cover ADF activity runs
```

Common types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `chore`, `ci`. Mark breaking
changes with `!` (for example `feat!:`) and explain them in the body.

A DCO-style `Signed-off-by` line is not required.

## Pull requests

- Keep each pull request focused on one change.
- Update `CHANGELOG.md` under `Unreleased` for user-visible changes.
- Fill in the pull request template, including how you tested the change.

Contributions are accepted under the project's [Apache License 2.0](LICENSE).
