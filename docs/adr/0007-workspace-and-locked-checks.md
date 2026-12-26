# ADR 0007: Lock the Python and JavaScript workspaces independently

Status: Proposed

## Context

ProspectFlow will evolve its existing Flask runtime and browser UI in phases. The current application and the 39 HTTP routes must remain usable while the new packages are built. Dependency drift can hide parity failures; local and CI verification should execute the same tasks.

## Alternatives

1. Keep pip requirements and a single npm project. This avoids changing bootstrap commands but does not model dependencies between future frontend packages; unlocked Python transitive dependencies can drift.
2. Use pnpm workspaces with Turborepo and an independent uv project lock. Each ecosystem gets its native resolver; the root links the checks without making Node a Python runtime dependency. This adds tooling but preserves the working Flask UI during migration.
3. Split into separate repositories and deployment pipelines. This gives independent release cadence but loses atomic contract changes and adds source and CI coordination without a separate deployment requirement.

## Decision

Adopt option 2 with [pnpm workspaces](https://pnpm.io/workspaces), [Turborepo tasks](https://turborepo.dev/docs/crafting-your-repository/configuring-tasks) and the [uv project layout](https://docs.astral.sh/uv/concepts/projects/layout/). Enforce `uv sync --locked` and `pnpm install --frozen-lockfile` in GitHub Actions. Keep `pip install .` working as a consumer install and test wheel installation independently. Keep legacy frontend checks as a real workspace until React covers the same behavior; disable caching for the legacy tasks because they read the existing app outside that workspace.

## Consequences

Reproducible contributor checks depend on both lock files. CI exercises the same Flask release and UI gates as before, including isolated package installation and browser tests. Node remains optional for running the installed app in this phase. Local development documents the required versions without changing the production Python entrypoints. Future changes to the route manifest require a deliberate contract decision.
