"""Podcasts page (Member 3) - MySQL CRUD.

Tables: Podcast, Host, Hosts (M:N podcast-host), Episode (weak entity, read-only count here)

    GET  /podcasts/                 -> list + search + language filter   (Read)
    POST /podcasts/create           -> add podcast (+ its hosts)          (Create)
    POST /podcasts/<id>/update      -> edit podcast (+ its hosts)         (Update)
    POST /podcasts/<id>/delete      -> delete (episodes + host links      (Delete)
                                       cascade via ON DELETE CASCADE)

This file is the REFERENCE PATTERN for the other MySQL pages.
"""
import re

from flask import Blueprint, flash, redirect, render_template, request, url_for

from db import get_mysql, mysql_query

bp = Blueprint("podcasts", __name__, url_prefix="/podcasts")

LANG_RE = re.compile(r"^[A-Za-z \-]+$")


# ------------------------------------------------------------ helpers ----
def read_form(form):
    """Return (data, errors) from the add/edit form."""
    data = {
        "title": form.get("title", "").strip(),
        "description": form.get("description", "").strip() or None,
        "language": form.get("language", "").strip() or None,
        "host_ids": form.getlist("host_ids"),
    }
    errors = []
    if not data["title"]:
        errors.append("Title is required.")
    elif len(data["title"]) > 200:
        errors.append("Title must be at most 200 characters.")
    if data["description"] and len(data["description"]) > 2000:
        errors.append("Description must be at most 2000 characters.")
    if data["language"]:
        if len(data["language"]) > 30:
            errors.append("Language must be at most 30 characters.")
        elif not LANG_RE.match(data["language"]):
            errors.append("Language may contain letters only.")

    try:
        data["host_ids"] = sorted({int(h) for h in data["host_ids"]})
    except ValueError:
        errors.append("Invalid host selection.")
        data["host_ids"] = []
    if data["host_ids"]:
        placeholders = ",".join(["%s"] * len(data["host_ids"]))
        found = mysql_query(f"SELECT host_id FROM Host WHERE host_id IN ({placeholders})",
                            tuple(data["host_ids"]))
        if len(found) != len(data["host_ids"]):
            errors.append("One of the selected hosts does not exist.")
    return data, errors


def flash_errors(errors):
    flash("Please correct the following errors: " + " ".join(errors), "danger")


def save_hosts(cur, podcast_id, host_ids):
    cur.execute("DELETE FROM Hosts WHERE podcast_id=%s", (podcast_id,))
    for hid in host_ids:
        cur.execute("INSERT INTO Hosts (host_id, podcast_id) VALUES (%s, %s)", (hid, podcast_id))


# --------------------------------------------------------------- READ ----
@bp.route("/")
def index():
    q = request.args.get("q", "").strip()
    lang = request.args.get("language", "").strip()

    where, params = [], []
    if q:
        where.append("(p.title LIKE %s OR p.description LIKE %s OR h.name LIKE %s)")
        params += [f"%{q}%"] * 3
    if lang:
        where.append("p.language = %s")
        params.append(lang)
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    sql = f"""
        SELECT p.podcast_id, p.title, p.description, p.language,
               COUNT(DISTINCT e.episode_no) AS episode_count,
               GROUP_CONCAT(DISTINCT h.name ORDER BY h.name SEPARATOR ', ') AS host_names,
               GROUP_CONCAT(DISTINCT h.host_id) AS host_ids
        FROM Podcast p
        LEFT JOIN Episode e ON e.podcast_id = p.podcast_id
        LEFT JOIN Hosts hs  ON hs.podcast_id = p.podcast_id
        LEFT JOIN Host h    ON h.host_id = hs.host_id
        {where_sql}
        GROUP BY p.podcast_id, p.title, p.description, p.language
        ORDER BY p.podcast_id
    """
    try:
        rows = mysql_query(sql, tuple(params))
        # host filter in WHERE hides other hosts of the same podcast -> recompute hosts
        if q and rows:
            ids = tuple(r["podcast_id"] for r in rows)
            ph = ",".join(["%s"] * len(ids))
            full = mysql_query(f"""
                SELECT hs.podcast_id,
                       GROUP_CONCAT(h.name ORDER BY h.name SEPARATOR ', ') AS host_names,
                       GROUP_CONCAT(h.host_id) AS host_ids
                FROM Hosts hs JOIN Host h ON h.host_id = hs.host_id
                WHERE hs.podcast_id IN ({ph}) GROUP BY hs.podcast_id""", ids)
            by_id = {f["podcast_id"]: f for f in full}
            for r in rows:
                f = by_id.get(r["podcast_id"], {})
                r["host_names"], r["host_ids"] = f.get("host_names"), f.get("host_ids")
        for r in rows:
            r["host_ids"] = [int(x) for x in str(r["host_ids"]).split(",")] if r["host_ids"] else []
        languages = [r["language"] for r in mysql_query(
            "SELECT DISTINCT language FROM Podcast WHERE language IS NOT NULL ORDER BY language")]
        hosts = mysql_query("SELECT host_id, name FROM Host ORDER BY name")
        total = mysql_query("SELECT COUNT(*) AS n FROM Podcast")[0]["n"]
    except Exception as e:  # noqa: BLE001
        flash(f"Could not load podcasts: {e}", "danger")
        rows, languages, hosts, total = [], [], [], 0

    return render_template("podcasts.html", rows=rows, q=q, lang=lang,
                           languages=languages, hosts=hosts, total=total)


# ------------------------------------------------------------- CREATE ----
@bp.route("/create", methods=["POST"])
def create():
    data, errors = read_form(request.form)
    if errors:
        flash_errors(errors)
        return redirect(url_for("podcasts.index"))

    conn = get_mysql()
    cur = conn.cursor()
    try:
        # Podcast.podcast_id has no AUTO_INCREMENT in the schema -> next id = MAX + 1
        cur.execute("SELECT COALESCE(MAX(podcast_id), 0) + 1 FROM Podcast FOR UPDATE")
        new_id = cur.fetchone()[0]
        cur.execute("INSERT INTO Podcast (podcast_id, title, description, language) "
                    "VALUES (%s, %s, %s, %s)",
                    (new_id, data["title"], data["description"], data["language"]))
        save_hosts(cur, new_id, data["host_ids"])
        conn.commit()
        flash(f'Podcast "{data["title"]}" added successfully!', "success")
    except Exception as e:  # noqa: BLE001
        conn.rollback()
        flash(f"Could not add podcast: {e}", "danger")
    finally:
        cur.close()
    return redirect(url_for("podcasts.index"))


# ------------------------------------------------------------- UPDATE ----
@bp.route("/<int:podcast_id>/update", methods=["POST"])
def update(podcast_id):
    data, errors = read_form(request.form)
    if errors:
        flash_errors(errors)
        return redirect(url_for("podcasts.index"))

    conn = get_mysql()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE Podcast SET title=%s, description=%s, language=%s WHERE podcast_id=%s",
                    (data["title"], data["description"], data["language"], podcast_id))
        if cur.rowcount == 0:
            cur.execute("SELECT 1 FROM Podcast WHERE podcast_id=%s", (podcast_id,))
            if cur.fetchone() is None:
                raise ValueError("podcast not found")
        save_hosts(cur, podcast_id, data["host_ids"])
        conn.commit()
        flash(f'Podcast "{data["title"]}" updated successfully!', "success")
    except Exception as e:  # noqa: BLE001
        conn.rollback()
        flash(f"Could not update podcast: {e}", "danger")
    finally:
        cur.close()
    return redirect(url_for("podcasts.index"))


# ------------------------------------------------------------- DELETE ----
@bp.route("/<int:podcast_id>/delete", methods=["POST"])
def delete(podcast_id):
    conn = get_mysql()
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM Podcast WHERE podcast_id=%s", (podcast_id,))
        conn.commit()
        if cur.rowcount:
            flash("Podcast deleted (its episodes and host links were removed too).", "success")
        else:
            flash("Podcast not found.", "warning")
    except Exception as e:  # noqa: BLE001
        conn.rollback()
        flash(f"Could not delete podcast: {e}", "danger")
    finally:
        cur.close()
    return redirect(url_for("podcasts.index"))
