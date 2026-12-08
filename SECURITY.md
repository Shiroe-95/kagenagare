# Security Policy

Kagenagare processes pipeline error output that can contain credentials, account
identifiers and personal data, so its redaction and privacy guarantees are treated as
security features.

## Supported versions

The project is in alpha. Only the latest released version and the `main` branch receive
security fixes.

| Version | Supported |
| ------- | --------- |
| 0.1.x   | Yes       |
| < 0.1   | No        |

## Reporting a vulnerability

Please **do not** open a public issue, discussion or pull request for a security problem.

Report it privately through GitHub's private vulnerability reporting:

1. Go to <https://github.com/Shiroe-95/kagenagare/security/advisories/new>
   (repository **Security** tab, then **Report a vulnerability**).
2. Describe the issue, the affected version or commit, and the steps to reproduce it.
3. Use **synthetic** secrets and data in your report and reproducer. Never paste a real
   credential, even an expired one.

This is a volunteer-maintained project, so responses are best effort. The aim is to
acknowledge a report within 7 days, agree on a fix and disclosure timeline with you, and
credit you in the advisory and changelog unless you prefer to stay anonymous.

## Scope

In scope:

- **Redaction bypasses.** Any input where a secret or piece of personal data that
  Kagenagare claims to mask (see the privacy model in [README.md](README.md)) appears
  unmasked in a `text`, `markdown` or `json` report, in evidence snippets, or in the text
  sent by `--llm`. Formats that are plausibly common in cloud error messages but not
  masked at all are also welcome as reports; they may be handled as a hardening fix rather
  than an advisory.
- **Unexpected data egress.** Any network request made without `--llm`, or any `--llm`
  request that contains more than the fields documented in the README.
- **API key exposure.** The `ANTHROPIC_API_KEY` value appearing in output, errors or logs.
- Crashes or resource exhaustion triggered by crafted input JSON that could affect
  automated (CI) use.

Out of scope:

- Behaviour that is documented as intended, such as pipeline and activity names being sent
  unredacted with `--llm` (suggestions to change this are still welcome as issues).
- The content or accuracy of the analysis text returned by the LLM provider.
- Vulnerabilities in the cloud provider CLIs, the LLM provider's API, or Python itself.
- Secrets that remain in your own input files on disk; Kagenagare never modifies its input.
