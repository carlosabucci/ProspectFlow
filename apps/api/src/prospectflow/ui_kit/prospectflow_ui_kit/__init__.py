"""Framework-light Jinja components and CSS for a Flask workspace."""

from flask import Blueprint, Flask


def register_ui_kit(app: Flask) -> None:
    """Mount the kit under its own template and asset namespace."""
    app.register_blueprint(
        Blueprint(
            "pf_ui",
            __name__,
            template_folder="templates",
            static_folder="static",
            static_url_path="/ui-kit",
        )
    )
