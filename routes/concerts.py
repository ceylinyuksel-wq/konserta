"""Concerts page (Member 4 - MySQL).

Follow the same pattern as routes/podcasts.py:
index (Read + search), create, <id>/update, <id>/delete.
"""
from flask import Blueprint, render_template

bp = Blueprint("concerts", __name__, url_prefix="/concerts")


@bp.route("/")
def index():
    return render_template("placeholder.html", title="Concerts", owner="Member 4 - MySQL")
