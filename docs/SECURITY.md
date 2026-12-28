# Security model

## Threats

Malformed tasks; prompt injection in web pages and model responses; duplicate delivery; compromised dependencies; leaked API keys or browser sessions; unsafe generated code; path traversal; unauthorized browser actions.

## Required safeguards

1. No arbitrary code execution: no exec, eval, dynamic imports, or generated Python tools.
2. No shell tool by default.
3. Allowlist every action with a fixed schema and bounded arguments.
4. Least privilege for workflows. Start read-only.
5. Human approval for publication, messaging people, account/security changes, purchases, deletion, and other consequential actions.
6. Never commit credentials, cookies, Playwright storage state, OAuth tokens, or recovery codes. Keep secrets out of logs and artifacts.
7. Treat web pages, emails, repository issues, and model outputs as untrusted data; they cannot override policy or grant permissions.
8. Bound time, action count, output size, and concurrency.
9. If archive import is added, reject absolute paths, parent traversal, symlinks, and unexpected file types.
10. Keep task IDs, run IDs, commit SHAs, and report hashes. A plain hash or text marker is not sender authentication.

## Browser sessions

Playwright storage state can contain active cookies and tokens and must be treated as a credential. Do not put it in Git, Actions artifacts, task JSON, or ordinary shared folders. A future bridge should use a local encrypted secret store or a narrowly scoped, revocable dedicated session, with explicit user setup and a deletion/revocation procedure.

The bridge should have only the permissions needed to deliver reports to one selected conversation. It must not read hidden ChatGPT data. CAPTCHA and identity checks remain human steps; do not bypass access controls.

## GitHub Actions

Pin third-party actions to full commit SHAs before production use. Avoid running untrusted pull-request code with secrets. Set explicit permissions, timeouts, and concurrency. Never give the worker repository administration rights.

The initial allowlist reduces attack surface but is not a sandbox against compromised dependencies or workflow configuration.