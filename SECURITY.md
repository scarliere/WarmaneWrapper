# Security reports

Use GitHub private vulnerability reporting under the repository Security tab when enabled. If unavailable, ask the maintainer to enable a private reporting channel without disclosing the vulnerability. Keep sensitive details out of public issues.

Include the affected version, OS, impact and a minimal offline reproduction. Remove tokens, cookies, personal identifiers, raw responses and local databases. Never test against live accounts or bypass upstream controls.

Maintainers should confirm the issue with synthetic data, add a regression test, review dependencies and document the fixed version. Rotate any exposed credentials independently of the release process.
