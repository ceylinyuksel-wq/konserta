"""Songs page (Member 2 - MySQL).

Follow the same pattern as routes/podcasts.py:
index (Read + search), create, <id>/update, <id>/delete.
"""
from flask import Blueprint, render_template

bp = Blueprint("songs", __name__, url_prefix="/songs")


@bp.route("/")
def index():
    return render_template("placeholder.html", title="Songs", owner="Member 2 - MySQL")
