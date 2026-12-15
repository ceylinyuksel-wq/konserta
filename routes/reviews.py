"""Reviews page (Member 1 - MongoDB (use db.get_mongo_db()['reviews'])).

Follow the same pattern as routes/podcasts.py:
index (Read + search), create, <id>/update, <id>/delete.
"""
from flask import Blueprint, render_template

bp = Blueprint("reviews", __name__, url_prefix="/reviews")


@bp.route("/")
def index():
    return render_template("placeholder.html", title="Reviews", owner="Member 1 - MongoDB (use db.get_mongo_db()['reviews'])")
