# ADR 0006: Ship a standalone Flask UI kit alongside the app

Status: Proposed

## Context

Seven screens need a stable layout and common controls, without replacing the Flask runtime or changing routes, data formats, or installation for existing users. The reusable package must work without the ProspectFlow app, providers, or any JavaScript build at runtime.

## Alternatives

1. Keep shared templates inside the application. Simple, but another Flask project would need to install the lead and outreach application to reuse them.
2. Publish a Flask/Jinja wheel from a separate source folder and bundle that same folder under the app's private Python namespace. Both targets can share one implementation and one asset set without cross-install conflicts or registry lookup during app installation.
3. Move the UI to a React build and separate frontend runtime. More component tooling, at the cost of migrating behavior, changing deployment and duplicating more application glue.

## Decision

Use option 2. Register the reusable kit as a Flask blueprint. Jinja macros receive plain labels, values and URLs. Keep route mapping, translations, event bindings, HTTP/SSE and browser chart data in the app. Use Biome for CSS/JS/JSON and fail on warnings; use Python and Chromium tests for template and runtime contracts the frontend linter does not cover.

## Consequences

Maintain one copy of the visual primitives. Test both wheels from outside the source checkout and keep their package data in sync. Tests and build tooling may require Node; production does not. Reevaluate a separate frontend build only if there is a measured need.
