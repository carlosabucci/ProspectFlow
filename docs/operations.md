# Local operations

## Run the demo

`python -m scripts.demo` binds to `127.0.0.1:5050` and deletes the synthetic workbook when stopped with Ctrl+C. It uses the same spreadsheet preview/download views as the app. Writes and live integrations are out of scope. Do not deploy it or the regular development server as a public service.

Regenerate the screenshots and GIF with Chromium and FFmpeg installed:

```bash
python -m playwright install chromium
python -m scripts.capture_demo
```

Use `--browser /path/to/chrome` to use an installed Chromium/Chrome executable instead. Use `--output` to select another directory. Only requests to the temporary local demo origin are allowed in the capture browser. For desktop and mobile CRM checks (including a real write to disposable fixture data), run `python -m scripts.check_browser`.

## Run the original app

`python server.py` listens on `127.0.0.1:5000` by default, and opens a browser. `python server.py --no-browser --port 5051` runs on a different loopback port without opening a browser. `--lan` opts in to access from another device on a trusted private network. Do not use LAN mode on a public or shared network.

CRM status and notes are stored in `data/logs/crm_status.json`. Back it up before edits outside the app. If a save fails or the state is unreadable, do not delete the file to make the error disappear. Stop the local app and restore a verified backup. The app keeps the existing file intact on a failed save and is designed for one process writing to the data directory.

Starting Flask does not configure any external provider. Do not use production accounts or real contact data for reviews or automated tests. The example environment and credential files describe the expected local configuration. Keep `.env`, credentials, session state and workbook data out of version control. The Flask [development server documentation](https://flask.palletsprojects.com/en/stable/server/) describes why it is not a production deployment target.

## Verification

| Target | Dependency install | Checks | Browser demo |
| --- | --- | --- | --- |
| Linux / Python 3.10 | Passed | Passed | Passed with installed Chrome |
| Linux / Python 3.12 | Set up in CI; see the matching GitHub Actions run | Not run locally | Not run locally |
| Windows / Python 3.10 and 3.12 | Set up in CI; see the matching GitHub Actions run | Not run locally | Not run locally |
| macOS | Not run | Not run | Not run |

The check command lints and type-checks the new feature modules, test and demo code, runs tests, checks byte compilation and verifies installed dependencies. It does not claim the legacy codebase is fully type-checked. A separate Linux CI job runs the browser check against fictional data without calling providers.
