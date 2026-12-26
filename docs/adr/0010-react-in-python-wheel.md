# 0010: Ship the React UI in the Python wheel

Status: Accepted, supersedes the standalone Jinja wheel in ADR 0006.

Keep the `prospectflow` Python distribution and both existing commands. Flask serves the checked-in Vite bundle on the existing pages without a Node process. No catch-all route is added. The validated language query and cookie set the initial language. The read-only demo sets a separate marker and restricts its own routes.

Maintainers run `pnpm web:bundle` after frontend changes. CI rebuilds and compares the bundle, and installs the wheel outside the checkout, where Chromium checks the HTML routes and demo with the app's PATH restricted to the virtual environment. The generated files increase repository size, but installation and normal usage do not need the Node toolchain or a separate site.
