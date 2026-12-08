## Summary

<!-- What does this change and why? Link related issues, e.g. "Closes #12". -->

## Type of change

- [ ] Bug fix
- [ ] New or improved classifier rule
- [ ] New connector
- [ ] Redaction change
- [ ] Documentation
- [ ] Other:

## How was this tested?

<!-- Commands you ran and what you observed. -->

- [ ] `uv run ruff check .` passes
- [ ] `uv run pytest` passes
- [ ] Added or updated tests for the change

## Checklist

- [ ] No new runtime dependencies (standard library only)
- [ ] No cloud API calls and no network access outside `--llm`
- [ ] Any new printed or LLM-bound text goes through `redact()`
- [ ] Fixtures and examples contain only synthetic data, no real secrets or identifiers
- [ ] README updated if behaviour, inputs, categories or flags changed
- [ ] `CHANGELOG.md` updated under `Unreleased` for user-visible changes
- [ ] Commit messages follow Conventional Commits
