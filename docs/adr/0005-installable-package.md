# ADR 0005: Package the application without packaging local state

Status: Proposed

## Context

A checkout can start the UI, but an install must also include the HTML templates and resolve a writable directory for data and settings. The priorities are installation outside the repository, parity for existing users, and avoiding accidental distribution of local state.

## Alternatives

1. Document `pip install -r requirements.txt` and keep running from a checkout. It is the smallest change, but does not yield an installable application or a wheel.
2. Package the Flask application, console commands and templates in a wheel. Point an installed app at a separate workspace, while preserving checkout paths and the old entrypoints. Its cost is a small build contract without requiring an application rewrite or migration.
3. Containerize the app as the first distribution step. A container could pin the system environment, but introduces a runtime and separate browser, loopback and volume setup for a local tool. It does not replace the requested Python package.

## Decision

Use setuptools, `pyproject.toml` project metadata, and an explicit template allowlist. Keep `server.py` as a compatibility entrypoint and retain the existing `core` imports. For installed copies, `~/.prospectflow` is the default workspace; `PROSPECTFLOW_HOME` overrides it. Checkouts keep repo-relative state. The [Python packaging specification](https://packaging.python.org/en/latest/specifications/pyproject-toml/) and [setuptools package data guide](https://setuptools.pypa.io/en/latest/userguide/datafiles.html) were consulted in December 2026.

## Consequences

The package contains no credentials, configuration file, lead data or browser profile. It does not migrate old data or publish to a registry. Source and installed entrypoints are tested; the wheel smoke test runs both commands against loopback only. Live providers are not verified by the wheel smoke test.
