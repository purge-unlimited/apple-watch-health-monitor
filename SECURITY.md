# Security Policy

## Sensitive data

This repository must never contain:

- SQLite databases or database backups containing real health measurements
- Generated health reports
- MQTT credentials, API keys, tokens, cookies, private keys, or environment files
- Personal contact identifiers, private server addresses, or local absolute paths

If a sensitive file is committed, remove it from the working tree and Git history, rotate every exposed credential, and review whether the repository should be made private or deleted.

## Deployment boundary

The application listens on `127.0.0.1` by default and does not implement application-level authentication. Do not expose it directly to an untrusted network. Use a private overlay network with access controls or an authenticated reverse proxy.

## Reporting a vulnerability

Do not open a public issue containing personal health data or credentials. Use GitHub's private security advisory feature for this repository.

