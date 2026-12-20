"""Artists & Songs page (Member 2 - Ilgın) - MySQL CRUD.

Two tabs on one page (same layout as Concerts & Tickets):

Artists tab  (Artist, RecordLabel)
    GET  /songs/?tab=artists            -> list + search + label filter        (Read)
    POST /songs/artists/create          -> add artist                          (Create)
    POST /songs/artists/<id>/update     -> edit artist                         (Update)
    POST /songs/artists/<id>/delete     -> delete artist (links cascade)       (Delete)

Songs tab    (Song, Album, Genre, Performs_On, Song_Genre)
    GET  /songs/                        -> list + search + genre filter        (Read)
    POST /songs/create                  -> add song + performers + genres      (Create)
    POST /songs/<id>/update             -> edit song + performers + genres     (Update)
    POST /songs/<id>/delete             -> delete song (links cascade)         (Delete)

Every query is parameterised (no string-built SQL with user input) and every
form is validated on the server as well as in the browser.
"""
from contextlib import contextmanager
from datetime import date
import re

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from mysql.connector import Error, errorcode

from db import get_mysql, mysql_query

bp = Blueprint("songs", __name__, url_prefix="/songs")

DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


# ------------------------------------------------------------ helpers ----
def required_text(field, label, limit):
    value = request.form.get(field, "").strip()
    if not value or len(value) > limit:
        raise ValueError(f"{label} must be between 1 and {limit} characters.")
    return value


def optional_text(field, label, limit):
    value = request.form.get(field, "").strip()
    if len(value) > limit:
        raise ValueError(f"{label} must be at most {limit} characters.")
    return value or None


def record_id(value, label):
    try:
        number = int(value)
        if 1 <= number <= 2_147_483_647:
            return number
    except (TypeError, ValueError):
        pass
    raise ValueError(f"Select a valid {label}.")


def optional_id(field, label):
    value = request.form.get(field, "").strip()
    return record_id(value, label) if value else None


def id_list(field, label):
    return sorted({record_id(item, label) for item in request.form.getlist(field)})


def optional_date(field, label):
    value = request.form.get(field, "").strip()
    if not value:
        return None
    try:
        if DATE.fullmatch(value) and int(value[:4]) >= 1000:
            return date.fromisoformat(value)
    except ValueError:
        pass
    raise ValueError(f"Enter a valid {label}.")


def duration_seconds():
    value = request.form.get("duration", "").strip()
    if value.isdigit() and 1 <= int(value) <= 86400:
        return int(value)
    raise ValueError("Duration must be a whole number of seconds between 1 and 86400.")


def artist_form():
    return (
        required_text("stage_name", "Stage name", 100),
        optional_text("biography", "Biography", 2000),
        optional_id("label_id", "record label"),
    )


def song_form():
    title = required_text("title", "Title", 200)
    duration = duration_seconds()
    release_date = optional_date("release_date", "release date")
    album_id = optional_id("album_id", "album")
    main_ids = id_list("main_ids", "main artist")
    featured_ids = id_list("featured_ids", "featured artist")
    genre_ids = id_list("genre_ids", "genre")
    if set(main_ids) & set(featured_ids):
        raise ValueError("An artist cannot be both main and featured on the same song.")
    return (title, duration, release_date, album_id), main_ids, featured_ids, genre_ids


@contextmanager
def write_record(label, success_message):
    """Commit one form submission, including related rows, as a single change."""
    try:
        connection = get_mysql()
        cursor = connection.cursor()
        try:
            yield cursor
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.close()
    except ValueError as error:
        flash(str(error), "danger")
    except Error as error:
        if error.errno == errorcode.ER_NO_REFERENCED_ROW_2:
            flash("A selected record no longer exists. Refresh and choose again.", "danger")
        elif error.errno == errorcode.ER_DATA_TOO_LONG:
            flash("One of the values is too long.", "danger")
        else:
            current_app.logger.exception("Could not save %s change", label)
            flash(f"Could not save the {label} change. Please try again.", "danger")
    else:
        flash(success_message, "success")


def require_updated(cursor, table, column, identifier):
    # MySQL also reports zero changed rows for an unchanged form.
    if cursor.rowcount == 0:
        cursor.execute(f"SELECT 1 FROM {table} WHERE {column} = %s FOR UPDATE", (identifier,))
        if cursor.fetchone() is None:
            raise ValueError(f"{table} not found. It may already have been deleted.")


def replace_performers(cursor, song_id, main_ids, featured_ids):
    cursor.execute("DELETE FROM Performs_On WHERE song_id = %s", (song_id,))
    rows = [(a, song_id, "main") for a in main_ids] + [(a, song_id, "featured") for a in featured_ids]
    if rows:
        cursor.executemany(
            "INSERT INTO Performs_On (artist_id, song_id, role) VALUES (%s, %s, %s)", rows)


def replace_genres(cursor, song_id, genre_ids):
    cursor.execute("DELETE FROM Song_Genre WHERE song_id = %s", (song_id,))
    if genre_ids:
        cursor.executemany(
            "INSERT INTO Song_Genre (song_id, genre_id) VALUES (%s, %s)",
            [(song_id, g) for g in genre_ids])


def mmss(seconds):
    return f"{seconds // 60}:{seconds % 60:02d}"


# --------------------------------------------------------------- READ ----
def list_artists(search, label_id):
    pattern = f"%{search}%"
    return mysql_query("""
        SELECT a.artist_id, a.stage_name, a.biography, a.label_id,
               l.name AS label_name,
               (SELECT COUNT(*) FROM Performs_On po WHERE po.artist_id = a.artist_id) AS song_count
        FROM Artist a
        LEFT JOIN RecordLabel l ON l.label_id = a.label_id
        WHERE (%s IS NULL OR a.label_id = %s)
          AND (a.stage_name LIKE %s OR a.biography LIKE %s OR l.name LIKE %s)
        ORDER BY a.stage_name, a.artist_id
    """, (label_id, label_id, pattern, pattern, pattern))


def list_songs(search, genre_id):
    pattern = f"%{search}%"
    rows = mysql_query("""
        SELECT s.song_id, s.title, s.duration, s.release_date, s.album_id,
               al.title AS album_title
        FROM Song s
        LEFT JOIN Album al ON al.album_id = s.album_id
        WHERE (%s IS NULL OR EXISTS (
                  SELECT 1 FROM Song_Genre sg WHERE sg.song_id = s.song_id AND sg.genre_id = %s))
          AND (s.title LIKE %s OR al.title LIKE %s OR EXISTS (
                  SELECT 1 FROM Performs_On po JOIN Artist a ON a.artist_id = po.artist_id
                  WHERE po.song_id = s.song_id AND a.stage_name LIKE %s))
        ORDER BY s.song_id
    """, (genre_id, genre_id, pattern, pattern, pattern))

    performers, genres = {}, {}
    for r in mysql_query("""
        SELECT po.song_id, po.role, a.artist_id, a.stage_name
        FROM Performs_On po JOIN Artist a ON a.artist_id = po.artist_id
        ORDER BY po.role, a.stage_name
    """):
        performers.setdefault(r["song_id"], []).append(r)
    for r in mysql_query("""
        SELECT sg.song_id, g.genre_id, g.name
        FROM Song_Genre sg JOIN Genre g ON g.genre_id = sg.genre_id
        ORDER BY g.name
    """):
        genres.setdefault(r["song_id"], []).append(r)

    for row in rows:
        people = performers.get(row["song_id"], [])
        row["main"] = [p for p in people if p["role"] == "main"]
        row["featured"] = [p for p in people if p["role"] == "featured"]
        row["genres"] = genres.get(row["song_id"], [])
        row["length"] = mmss(row["duration"])
    return rows


@bp.get("/")
def index():
    tab = "artists" if request.args.get("tab") == "artists" else "songs"
    search = request.args.get("q", "").strip()
    filter_id = request.args.get("filter_id", type=int)
    context = dict(tab=tab, q=search, filter_id=filter_id, rows=[], labels=[], albums=[],
                   genres=[], artists=[], total=0, unavailable=False)
    try:
        if tab == "artists":
            context.update(
                rows=list_artists(search, filter_id),
                labels=mysql_query("SELECT label_id, name FROM RecordLabel ORDER BY name"),
                total=mysql_query("SELECT COUNT(*) AS n FROM Artist")[0]["n"],
            )
        else:
            context.update(
                rows=list_songs(search, filter_id),
                albums=mysql_query("SELECT album_id, title FROM Album ORDER BY title"),
                genres=mysql_query("SELECT genre_id, name FROM Genre ORDER BY name"),
                artists=mysql_query("SELECT artist_id, stage_name FROM Artist ORDER BY stage_name"),
                total=mysql_query("SELECT COUNT(*) AS n FROM Song")[0]["n"],
            )
    except Error:
        current_app.logger.exception("Could not load %s", tab)
        flash("Could not load records from MySQL. Check the database connection and try again.", "danger")
        context["unavailable"] = True
    return render_template("songs.html", **context)


# ------------------------------------------------------ songs: C / U / D ----
@bp.post("/create")
def create():
    with write_record("song", "Song created.") as cursor:
        values, main_ids, featured_ids, genre_ids = song_form()
        cursor.execute(
            "INSERT INTO Song (title, duration, release_date, album_id) VALUES (%s, %s, %s, %s)",
            values)
        song_id = cursor.lastrowid
        replace_performers(cursor, song_id, main_ids, featured_ids)
        replace_genres(cursor, song_id, genre_ids)
    return redirect(url_for("songs.index"))


@bp.post("/<int:song_id>/update")
def update(song_id):
    with write_record("song", "Song updated.") as cursor:
        values, main_ids, featured_ids, genre_ids = song_form()
        cursor.execute(
            "UPDATE Song SET title = %s, duration = %s, release_date = %s, album_id = %s "
            "WHERE song_id = %s",
            (*values, song_id))
        require_updated(cursor, "Song", "song_id", song_id)
        replace_performers(cursor, song_id, main_ids, featured_ids)
        replace_genres(cursor, song_id, genre_ids)
    return redirect(url_for("songs.index"))


@bp.post("/<int:song_id>/delete")
def delete(song_id):
    with write_record("song", "Song deleted (its performer and genre links were removed too).") as cursor:
        cursor.execute("DELETE FROM Song WHERE song_id = %s", (song_id,))
        if not cursor.rowcount:
            raise ValueError("Song not found. It may already have been deleted.")
    return redirect(url_for("songs.index"))


# ---------------------------------------------------- artists: C / U / D ----
@bp.post("/artists/create")
def create_artist():
    with write_record("artist", "Artist created.") as cursor:
        cursor.execute(
            "INSERT INTO Artist (stage_name, biography, label_id) VALUES (%s, %s, %s)",
            artist_form())
    return redirect(url_for("songs.index", tab="artists"))


@bp.post("/artists/<int:artist_id>/update")
def update_artist(artist_id):
    with write_record("artist", "Artist updated.") as cursor:
        cursor.execute(
            "UPDATE Artist SET stage_name = %s, biography = %s, label_id = %s WHERE artist_id = %s",
            (*artist_form(), artist_id))
        require_updated(cursor, "Artist", "artist_id", artist_id)
    return redirect(url_for("songs.index", tab="artists"))


@bp.post("/artists/<int:artist_id>/delete")
def delete_artist(artist_id):
    with write_record("artist", "Artist deleted (song, album and concert links were removed too).") as cursor:
        cursor.execute("DELETE FROM Artist WHERE artist_id = %s", (artist_id,))
        if not cursor.rowcount:
            raise ValueError("Artist not found. It may already have been deleted.")
    return redirect(url_for("songs.index", tab="artists"))
