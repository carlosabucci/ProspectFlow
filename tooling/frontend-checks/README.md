# Existing browser quality gates

This private workspace runs lint and tests for the live Flask/Jinja UI until its replacement passes the same contracts. The root `pnpm check:ui` command runs both tasks through Turborepo. Caching is disabled because these tasks read roots outside this workspace. Remove this package only after the React migration and its checks cover the same behavior.
