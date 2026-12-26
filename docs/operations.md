# Local operations

## Run the demo

`python -m scripts.demo` binds to `127.0.0.1:5050` and deletes the synthetic workbook when stopped with Ctrl+C. It uses the same spreadsheet preview/download views as the app. Writes and live integrations are out of scope. Do not deploy it or the regular development server as a public service.

Regenerate the screenshots and GIF with Chromium and FFmpeg installed:

```bash
python -m playwright install chromium
python -m scripts.capture_demo
```

Use `--browser /path/to/chrome` to use an installed Chromium/Chrome executable instead. Use `--output` to select another directory. Only requests to the temporary local demo origin are allowed in the capture browser. For the desktop and mobile read-only browser check, run `python -m scripts.check_browser`. `pnpm exec playwright test` also checks a real CRM write to disposable fixture data.

## Distribution and workspace

Build and install the wheel locally with `python -m pip wheel --no-deps --wheel-dir dist .` and `python -m pip install <wheel>`. The installed `prospectflow --no-browser` and `python -m prospectflow --no-browser` use the same loopback server. `prospectflow-demo` uses a disposable home in addition to its disposable workbook.

For a wheel install, the default workspace is `~/.prospectflow`. Checkouts and editable installs keep their existing repo-relative `data`, configuration and browser profile paths. `PROSPECTFLOW_HOME` overrides the root in either mode. To keep using an existing checkout's data in the installed app, point that variable at the checkout; nothing is moved automatically. Python code and the built UI are read from the installation, never from the writable workspace.

`python -m scripts.check_package` builds and installs the wheel in a fresh environment outside the checkout and checks the local and demo commands using HTTP (`--browser` also renders the installed pages in Chromium). It verifies that credentials and data are absent from the wheel. It needs dependency download access but does not call product providers.

## Run the original app

`python server.py` listens on `127.0.0.1:5000` by default, and opens a browser. `python server.py --no-browser --port 5051` runs on a different loopback port without opening a browser. `--lan` opts in to access from another device on a trusted private network. Sign in as `prospectflow` using the token in the temporary file named at startup. The token changes every run and the app prints only the file path. LAN is plain HTTP, so do not use it on a public or shared network.

CRM status and notes are stored in `data/logs/crm_status.json`. Back it up before edits outside the app. If a save fails or the state is unreadable, do not delete the file to make the error disappear. Stop the local app and restore a verified backup. The app keeps the existing file intact on a failed save and is designed for one process writing to the data directory.

Starting Flask does not configure any external provider. Do not use production accounts or real contact data for reviews or automated tests. The example environment and credential files describe the expected local configuration. Keep `.env`, credentials, session state and workbook data out of version control. The Flask [development server documentation](https://flask.palletsprojects.com/en/stable/server/) describes why it is not a production deployment target.

## Interface language

Brazilian Portuguese is the default. The PT and EN buttons switch the displayed interface and remember the choice in a browser cookie. You can also open `/?lang=en`, `/central?lang=en` or `/relatorio?lang=en`. Language does not change lead data, saved notes, API field names, currency, exported spreadsheets, or the language of provider-generated content and logs.

English UI strings live in `packages/i18n/src/locales/en.json` and ship in the bundled UI. Add UI labels to the catalog when updating a React view. The browser gate checks language switching, the CRM and spreadsheet preview, including that fixture names remain unchanged.

## Verification

| Target | Dependency install | Checks | Browser demo |
| --- | --- | --- | --- |
| Linux / Python 3.10 | Passed | Passed | Passed with installed Chrome |
| Linux / Python 3.12 | Set up in CI; see the matching GitHub Actions run | Not run locally | Not run locally |
| Windows / Python 3.10 and 3.12 | Set up in CI; see the matching GitHub Actions run | Not run locally | Not run locally |
| macOS | Not run | Not run | Not run |

The check command lints and type-checks the new feature modules, test and demo code, runs tests, checks byte compilation and verifies installed dependencies. It does not claim the legacy codebase is fully type-checked. A separate Linux CI job runs the browser check against fictional data without calling providers.

## Local file versions

ProspectFlow uses a per-file lock for updated JSON and XLSX writes, writes a complete file beside its destination, and then replaces the destination. Version 1 keeps the original JSON payload or workbook sheets so existing readers can still open them. The first managed update creates hidden `.schema.json` metadata and an exact `.v0.bak` of an existing file. Keep those files with a workspace backup. A corrupt managed JSON record is not overwritten automatically. In particular, a corrupt outreach log prevents a send from starting; restore a verified backup instead of deleting the log.

## One-command development

After `pnpm install --frozen-lockfile`, run `pnpm dev demo` for the read-only fixture or `pnpm dev real` for the local workspace. Each rebuilds the Vite assets and starts Flask with React and the API on a single loopback origin. There is no separate Vite proxy or live reload in this command. Regular wheel users still do not need Node.

The real CLI permits one running server per workspace. A process interrupted with a job running records that job as interrupted on the next start, without re-running its worker or sending again. The API reports `interrupted: true` for that job until a new explicit start. Each SSE stream keeps up to 1,000 recent events for cursor-based reconnects within the same process. If the cursor is too old or the server restarted, the client receives the current state and recent log history instead of replaying stale events.
