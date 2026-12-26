# ADR 0002: Use a read-only demo with synthetic data

Status: Proposed

## Context

Reviewers should see the real interface without sharing contacts, credentials or provider accounts. The [Flask development server guide](https://flask.palletsprojects.com/en/stable/server/) advises against production use (consulted December 2026). The priorities are reviewer convenience, data isolation, and fidelity to the actual product.

## Alternatives

1. Publish screenshots only. There is no server or secret exposure cost, but reviewers cannot interact with file preview or download.
2. Run a loopback demo with a read-only allowlist and a temporary fixture. Maintaining the allowlist costs some work, but the real UI and local spreadsheet contracts stay visible without enabling integrations.
3. Deploy the full app publicly with sandbox credentials. Browser access would be easier, but authentication, permanent hosting, and provider management add risk and cost outside this portfolio slice.

## Decision

Keep the interactive demo local and read-only, backed by generated workbooks, and publish captures in the repository for viewers who will not clone it.

## Consequences

The demo cannot show live outreach, discovery, or writes. Those behaviors need separate verification under controlled conditions. Its tests enforce the allowlist, and the capture tool rejects off-origin requests.
