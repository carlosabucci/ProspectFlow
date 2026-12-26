# ADR 0001: Keep a modular Flask monolith

Status: Proposed

## Context

The existing `server.py` (baseline commit `6c755f9`) mixes routes, workbook and CRM operations, and worker lifecycle. The key constraints are testability, local operability, and contract parity with the browser. Flask's [testing guide](https://flask.palletsprojects.com/en/stable/testing/) describes an in-process client; its [application factory guide](https://flask.palletsprojects.com/en/stable/patterns/appfactories/) shows how configuration can be isolated. Both consulted for Flask 3.1 in December 2026.

## Alternatives

1. Keep everything in the entrypoint. It has the lowest immediate cost and no new runtime, but local storage and handler logic remain entangled, limiting fast, isolated tests.
2. Extract modules inside one Flask process. It costs staged moves and boundary tests, but it keeps the existing deployment, routes, and workbook contract while making responsibilities testable.
3. Split the dashboard, API, and workers into deployable services. This could isolate failures, but adds transport, observability and deployment cost without a measured need for independent scaling.

## Decision

Keep one process and extract cohesive modules, local file and CRM operations first. Preserve HTTP, SSE, and XLSX/JSON compatibility at the existing boundaries.

## Consequences

Route handlers can shrink without changing clients. Live integrations remain operationally coupled until a measured constraint justifies changing that. Revisit independent deployment when fault isolation or scaling has evidence behind it.
