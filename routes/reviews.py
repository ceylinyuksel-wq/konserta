"""Reviews page (Member 1 - Artun) - MongoDB CRUD.

Reviews are stored in MongoDB (collection `reviews`). The user and the
reviewed item (song / album / podcast) are chosen from MySQL, so every
review points to a record that really exists in the relational database.

Routes:
    GET  /reviews                -> Read: list + search + filter
    POST /reviews/add            -> Create
    POST /reviews/<id>/edit      -> Update
    POST /reviews/<id>/delete    -> Delete
"""
from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, flash, redirect, render_template, request, url_for

from db import get_mongo_db, mysql_query

bp = Blueprint("reviews", __name__, url_prefix="/reviews")

TARGET_TYPES = {
    "song": ("SELECT song_id AS id, title FROM Song ORDER BY title", "Song"),
    "album": ("SELECT album_id AS id, title FROM Album ORDER BY title", "Album"),
    "podcast": ("SELECT podcast_id AS id, title FROM Podcast ORDER BY title", "Podcast"),
}
MAX_COMMENT_LEN = 1000


def reviews_col():
    return get_mongo_db()["reviews"]


def load_choices():
    """Users and reviewable items from MySQL, for the form dropdowns."""
    users = mysql_query("SELECT user_id, name FROM Users ORDER BY name")
    targets = {t: mysql_query(sql) for t, (sql, _label) in TARGET_TYPES.items()}
    return users, targets


def parse_object_id(review_id):
    try:
        return ObjectId(review_id)
    except (InvalidId, TypeError):
        return None


def parse_tags(raw):
    """'rock, live , rock' -> ['rock', 'live']"""
    tags = []
    for part in (raw or "").split(","):
        tag = part.strip().lower()
        if tag and tag not in tags:
            tags.append(tag)
    return tags


def validate_rating_comment(form, errors):
    rating = None
    try:
        rating = int(form.get("rating", ""))
        if not 1 <= rating <= 5:
            errors.append("Rating must be between 1 and 5.")
    except ValueError:
        errors.append("Rating is required and must be a whole number.")

    comment = (form.get("comment") or "").strip()
    if not comment:
        errors.append("Comment is required.")
    elif len(comment) > MAX_COMMENT_LEN:
        errors.append(f"Comment must be at most {MAX_COMMENT_LEN} characters.")
    return rating, comment


# ------------------------------------------------------------------ READ ----
@bp.route("/")
def index():
    q = (request.args.get("q") or "").strip()
    target_type = request.args.get("type") or ""
    min_rating = request.args.get("min_rating") or ""

    query = {}
    if q:
        pattern = {"$regex": q, "$options": "i"}   # case-insensitive search
        query["$or"] = [{"comment": pattern},
                        {"target_title": pattern},
                        {"user_name": pattern},
                        {"tags": pattern}]
    if target_type in TARGET_TYPES:
        query["target_type"] = target_type
    if min_rating.isdigit() and 1 <= int(min_rating) <= 5:
        query["rating"] = {"$gte": int(min_rating)}

    reviews, users, targets = [], [], {}
    try:
        reviews = list(reviews_col().find(query).sort("created_at", -1))
        for r in reviews:
            r["id"] = str(r["_id"])
    except Exception as e:  # noqa: BLE001
        flash(f"Could not read reviews from MongoDB: {e}", "danger")
    try:
        users, targets = load_choices()
    except Exception as e:  # noqa: BLE001
        flash(f"Could not load users/items from MySQL: {e}", "danger")

    return render_template(
        "reviews.html",
        reviews=reviews,
        users=users,
        targets=targets,
        target_types=TARGET_TYPES,
        filters={"q": q, "type": target_type, "min_rating": min_rating},
    )


# ---------------------------------------------------------------- CREATE ----
@bp.route("/add", methods=["POST"])
def add_review():
    form = request.form
    errors = []

    # user must exist in MySQL
    user = None
    try:
        rows = mysql_query("SELECT user_id, name FROM Users WHERE user_id = %s",
                           (int(form.get("user_id", "")),))
        user = rows[0] if rows else None
    except ValueError:
        pass
    if user is None:
        errors.append("Please select a valid user.")

    # reviewed item must exist in MySQL
    target_type = form.get("target_type", "")
    target = None
    if target_type not in TARGET_TYPES:
        errors.append("Please select what you are reviewing (song, album or podcast).")
    else:
        id_col = {"song": "song_id", "album": "album_id", "podcast": "podcast_id"}[target_type]
        table = TARGET_TYPES[target_type][1]
        try:
            rows = mysql_query(f"SELECT {id_col} AS id, title FROM {table} WHERE {id_col} = %s",
                               (int(form.get("target_id", "")),))
            target = rows[0] if rows else None
        except ValueError:
            pass
        if target is None:
            errors.append(f"Please select a valid {target_type}.")

    rating, comment = validate_rating_comment(form, errors)

    if errors:
        for err in errors:
            flash(err, "danger")
        return redirect(url_for("reviews.index"))

    reviews_col().insert_one({
        "user_id": user["user_id"],
        "user_name": user["name"],
        "target_type": target_type,
        "target_id": target["id"],
        "target_title": target["title"],
        "rating": rating,
        "comment": comment,
        "tags": parse_tags(form.get("tags")),
        "created_at": datetime.now(),
        "updated_at": None,
    })
    flash(f"Review for \"{target['title']}\" added successfully.", "success")
    return redirect(url_for("reviews.index"))


# ---------------------------------------------------------------- UPDATE ----
@bp.route("/<review_id>/edit", methods=["POST"])
def edit_review(review_id):
    oid = parse_object_id(review_id)
    if oid is None:
        flash("Invalid review id.", "danger")
        return redirect(url_for("reviews.index"))

    errors = []
    rating, comment = validate_rating_comment(request.form, errors)
    if errors:
        for err in errors:
            flash(err, "danger")
        return redirect(url_for("reviews.index"))

    result = reviews_col().update_one(
        {"_id": oid},
        {"$set": {"rating": rating,
                  "comment": comment,
                  "tags": parse_tags(request.form.get("tags")),
                  "updated_at": datetime.now()}},
    )
    if result.matched_count == 0:
        flash("Review not found. It may have been deleted.", "danger")
    else:
        flash("Review updated successfully.", "success")
    return redirect(url_for("reviews.index"))


# ---------------------------------------------------------------- DELETE ----
@bp.route("/<review_id>/delete", methods=["POST"])
def delete_review(review_id):
    oid = parse_object_id(review_id)
    if oid is None:
        flash("Invalid review id.", "danger")
        return redirect(url_for("reviews.index"))

    result = reviews_col().delete_one({"_id": oid})
    if result.deleted_count == 0:
        flash("Review not found. It may have already been deleted.", "danger")
    else:
        flash("Review deleted.", "success")
    return redirect(url_for("reviews.index"))
