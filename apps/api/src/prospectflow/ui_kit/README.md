# ProspectFlow UI kit

The kit is a separate Python distribution. Build it with `python -m pip wheel --no-deps prospectflow/ui_kit -w dist` from the repository root, then install the resulting `prospectflow_ui_kit` wheel in another Flask project. It does not read ProspectFlow settings, APIs or data, nor require Node at runtime.

```python
from flask import Flask, render_template
from prospectflow_ui_kit import register_ui_kit

app = Flask(__name__)
register_ui_kit(app)


@app.get("/")
def home():
    return render_template("home.html")
```

Extend `pf_ui/shell.html`, set `ui_locale` if needed, and override `title`, `navigation` and `content`. The macros in `pf_ui/components.html` provide headings, sidebar links, inline icons and metric cards. Supply your own labels, routes, values and behavior. Set `delta=True` on a metric to render an initially hidden badge; the kit cannot infer what counts mean. The optional `sparkline` macro renders empty chart markup; only the host app can supply real data. The kit fetches no remote assets.

The ProspectFlow app wheel includes the same sources under its own Python namespace so existing `pip install .` and local entrypoints keep working. The two distributions do not write the same import paths. Assets are served by the kit blueprint at `/ui-kit/`; app-specific styles and scripts are not shipped in the standalone wheel.

The UI uses [Geist](https://github.com/vercel/geist-font) and the wordmark uses [Playfair Display](https://fonts.google.com/specimen/Playfair+Display). Latin variable fonts ship locally, along with their separate SIL Open Font License 1.1 texts. Theme tokens such as `--ui-font` and `--ui-brand-font` can be overridden by the host.
