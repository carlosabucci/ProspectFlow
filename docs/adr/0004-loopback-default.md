# ADR 0004: Bind the application to loopback by default

Status: Proposed

## Context

ProspectFlow is a single-user development application with an isolated read-only portfolio demo. Existing users can use a second device on their own local network, but the application does not provide an authentication layer for a public service. The priorities are safe defaults, compatibility for local use and simple operations. See the [Flask development server guide](https://flask.palletsprojects.com/en/stable/server/) (consulted December 2026).

## Alternatives

1. Keep binding on every interface by default. It saves a setup step for mobile but increases exposure even for users who only want to use one computer; documentation alone does not prevent that.
2. Default to loopback and require an explicit LAN flag. It adds one step to a real LAN workflow, but reduces unintended exposure without removing that workflow.
3. Add hosted authentication and deployment now. It could support remote access, but introduces identity, hosting, storage and incident-response responsibilities without a need for this single-user application.

## Decision

The local entrypoint defaults to loopback. Access from another device requires opting into LAN mode from a trusted private network.

## Consequences

Existing integrations and routes are unchanged. Users who relied on the implicit LAN bind must pass `--lan`. Neither mode is a production deployment; keep recruiter access to the checked-in media and the isolated demo.
