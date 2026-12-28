# Security model

## Threats

Malformed tasks; prompt injection in web pages and model responses; duplicate delivery; compromised dependencies; leaked API keys or browser sessions; unsafe generated code; path traversal; unauthorized browser actions.

## Required safeguards

1. No arbitrary code execution: no exec, eval, dynamic imports, or generated Python tools.
2. No shell tool by default.
3. Allowlist every action with a fixed schema and bounded arguments.
4. Least privilege for workflows. Current registry tools are read-only; workflow write permission is used only to persist state.
5. Human approval for publication, messaging people, account/security changes, purchases, deletion, and other consequential actions.
6. Never commit credentials, cookies, Playwright storage state, OAuth tokens, or recovery codes. Keep secrets out of logs and artifacts.
7. Treat web pages, emails, repository issues, and model outputs as untrusted data; they cannot override policy or grant permissions.
8. Bound time, action count, output size, and concurrency.
9. If archive import is added, reject absolute paths, parent traversal, symlinks, and unexpected file types.
10. Keep task IDs, run IDs, commit SHAs, and report hashes. A plain hash or text marker is not sender authentication.

## Current tool registry

`agent/tools.py` is a closed registry with exact argument checks. Current tools:
- `echo`: deterministic test tool;
- `research_review`: offline structural evidence review of a supplied JSON bundle;
- `project_status`: counts and schema metadata only.

All are marked `read_only`. Unknown names, unexpected arguments, malformed research bundles, and oversized outputs are rejected. The registry does not interpret task text as code and has no network, shell, filesystem-write, messaging, or browser tools. The research review records URLs but does not fetch them or verify quotations.

## Browser sessions

Playwright storage state can contain active cookies and tokens and must be treated as a credential. Do not put it in Git, Actions artifacts, task JSON, or ordinary shared folders. A future bridge should use a local encrypted secret store or a narrowly scoped, revocable dedicated session, with explicit user setup and a deletion/revocation procedure.

The bridge should have only the permissions needed to deliver reports to one selected ChatGPT conversation. It must not read hidden ChatGPT data. CAPTCHA and identity checks remain human steps; do not bypass access controls.

## GitHub Actions

Pin third-party actions to full commit SHAs before production use. Avoid running untrusted pull-request code with secrets. Set explicit permissions, timeouts, and concurrency. Never give the worker repository administration rights.

The initial allowlist reduces attack surface but is not a sandbox against compromised dependencies or workflow configuration. Push-triggered inbox tasks are accepted only from commits to `main` under `tasks/inbox/*.json`; repository write access is therefore the gate for task submission.


## Telegram research adapter

The optional MTProto collector is standalone and must not run in GitHub Actions. Its session, consent manifest, and SQLite message database are local-only and must remain outside the public repository. The collector accepts only explicitly named sources, caps requested history per source, filters stored messages to sender IDs listed in the consent manifest, and emits counts rather than message text. It has no global search, source discovery, proxy rotation, rate-limit bypass, or cloud upload.

The manifest is an operator attestation, not proof of valid consent. Do not collect or process content unless access is authorized and all relevant users have given the required individual, informed, affirmative, continuing consent for the exact content/context and intended AI processing. Consent must also cover any transfer to an external model or service. A low message count is not a legal safe harbour. See docs/TELEGRAM_RESEARCH.md and Telegram's current API, Content Licensing, and Bot Developer terms.
