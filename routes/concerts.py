"""Concerts & Tickets page (Member 4 - Mahmut) - MySQL CRUD for concerts, performers, and tickets."""
from contextlib import contextmanager
from datetime import date, time
from decimal import Decimal
import re

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from mysql.connector import Error, errorcode

from db import get_mysql, mysql_query

bp = Blueprint("concerts", __name__, url_prefix="/concerts")

PRICE = re.compile(r"[0-9]{1,6}(?:\.[0-9]{1,2})?")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
TIME = re.compile(r"[0-9]{2}:[0-9]{2}(?::[0-9]{2})?")


def required_text(field, label, limit):
    value = request.form.get(field, "").strip()
    if not value or len(value) > limit:
        raise ValueError(f"{label} must be between 1 and {limit} characters.")
    return value


def record_id(value, label):
    try:
        number = int(value)
        if 1 <= number <= 2_147_483_647:
            return number
    except (TypeError, ValueError):
        pass
    raise ValueError(f"Select a valid {label}.")


def form_date(field, label):
    value = request.form.get(field, "")
    try:
        if DATE.fullmatch(value) and int(value[:4]) >= 1000:
            return date.fromisoformat(value)
    except ValueError:
        pass
    raise ValueError(f"Enter a valid {label}.")


def form_time():
    value = request.form.get("start_time", "")
    try:
        if TIME.fullmatch(value):
            return time.fromisoformat(value).isoformat()
    except ValueError:
        pass
    raise ValueError("Enter a valid start time.")


def concert_form():
    title = required_text("title", "Title", 200)
    concert_date = form_date("concert_date", "concert date")
    start_time = form_time()
    venue_id = record_id(request.form.get("venue_id"), "venue")
    artist_ids = sorted({record_id(item, "artist") for item in request.form.getlist("artist_ids")})
    return (title, concert_date, start_time, venue_id), artist_ids


def ticket_form():
    seat_no = required_text("seat_no", "Seat number", 10)
    purchase_date = form_date("purchase_date", "purchase date")
    price = request.form.get("purchase_price", "").strip()
    if not PRICE.fullmatch(price):
        raise ValueError("Enter a price from 0 to 999999.99 with up to two decimal places.")
    user_id = record_id(request.form.get("user_id"), "buyer")
    concert_id = record_id(request.form.get("concert_id"), "concert")
    return seat_no, purchase_date, Decimal(price), user_id, concert_id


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
        if error.errno == errorcode.ER_DUP_ENTRY and label == "ticket":
            flash("That seat is already booked for this concert.", "danger")
        elif error.errno == errorcode.ER_ROW_IS_REFERENCED_2 and label == "concert":
            flash("Delete this concert's tickets before deleting the concert.", "danger")
        elif error.errno == errorcode.ER_NO_REFERENCED_ROW_2:
            flash("A selected record no longer exists. Refresh and choose again.", "danger")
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


def replace_artists(cursor, concert_id, artist_ids):
    cursor.execute("DELETE FROM Performs_At WHERE concert_id = %s", (concert_id,))
    if artist_ids:
        cursor.executemany(
            "INSERT INTO Performs_At (concert_id, artist_id) VALUES (%s, %s)",
            [(concert_id, artist_id) for artist_id in artist_ids],
        )


def list_concerts(search):
    pattern = f"%{search}%"
    rows = mysql_query("""
        SELECT c.concert_id, c.title, c.concert_date, CAST(c.start_time AS CHAR) AS start_time,
               c.venue_id, v.name AS venue_name,
               (SELECT COUNT(*) FROM Ticket t WHERE t.concert_id = c.concert_id) AS ticket_count
        FROM Concert c
        JOIN Venue v ON v.venue_id = c.venue_id
        WHERE c.title LIKE %s OR v.name LIKE %s OR EXISTS (
            SELECT 1 FROM Performs_At pa
            JOIN Artist a ON a.artist_id = pa.artist_id
            WHERE pa.concert_id = c.concert_id AND a.stage_name LIKE %s
        )
        ORDER BY c.concert_date, c.start_time, c.concert_id
    """, (pattern, pattern, pattern))
    lineup = {}
    for row in mysql_query("""
        SELECT pa.concert_id, a.artist_id, a.stage_name
        FROM Performs_At pa JOIN Artist a ON a.artist_id = pa.artist_id
        ORDER BY a.stage_name, a.artist_id
    """):
        lineup.setdefault(row["concert_id"], []).append(row)
    for row in rows:
        row["artists"] = lineup.get(row["concert_id"], [])
    return rows


def list_tickets(search, concert_id):
    pattern = f"%{search}%"
    return mysql_query("""
        SELECT t.ticket_id, t.seat_no, t.purchase_date, t.purchase_price, t.user_id,
               t.concert_id, c.title AS concert_title, u.name AS buyer_name
        FROM Ticket t
        JOIN Concert c ON c.concert_id = t.concert_id
        JOIN Users u ON u.user_id = t.user_id
        WHERE (%s IS NULL OR t.concert_id = %s)
          AND (t.seat_no LIKE %s OR c.title LIKE %s OR u.name LIKE %s OR u.email LIKE %s)
        ORDER BY t.purchase_date DESC, t.ticket_id DESC
    """, (concert_id, concert_id, pattern, pattern, pattern, pattern))


@bp.get("/")
def index():
    tab = "tickets" if request.args.get("tab") == "tickets" else "concerts"
    search = request.args.get("q", "").strip()
    concert_id = request.args.get("concert_id", type=int) if tab == "tickets" else None
    context = dict(tab=tab, q=search, concert_id=concert_id, rows=[], venues=[],
                   artists=[], concerts=[], buyers=[], unavailable=False)
    try:
        if tab == "tickets":
            context.update(
                rows=list_tickets(search, concert_id),
                concerts=mysql_query("SELECT concert_id, title, concert_date FROM Concert ORDER BY concert_date, title"),
                buyers=mysql_query("SELECT user_id, name, email FROM Users ORDER BY name, user_id"),
            )
        else:
            context.update(
                rows=list_concerts(search),
                venues=mysql_query("SELECT venue_id, name FROM Venue ORDER BY name"),
                artists=mysql_query("SELECT artist_id, stage_name FROM Artist ORDER BY stage_name"),
            )
    except Error:
        current_app.logger.exception("Could not load %s", tab)
        flash("Could not load records from MySQL. Check the database connection and try again.", "danger")
        context["unavailable"] = True
    return render_template("concerts.html", **context)


@bp.post("/create")
def create():
    with write_record("concert", "Concert created.") as cursor:
        values, artists = concert_form()
        cursor.execute(
            "INSERT INTO Concert (title, concert_date, start_time, venue_id) VALUES (%s, %s, %s, %s)",
            values,
        )
        replace_artists(cursor, cursor.lastrowid, artists)
    return redirect(url_for("concerts.index"))


@bp.post("/<int:concert_id>/update")
def update(concert_id):
    with write_record("concert", "Concert updated.") as cursor:
        values, artists = concert_form()
        cursor.execute(
            "UPDATE Concert SET title = %s, concert_date = %s, start_time = %s, venue_id = %s "
            "WHERE concert_id = %s",
            (*values, concert_id),
        )
        require_updated(cursor, "Concert", "concert_id", concert_id)
        replace_artists(cursor, concert_id, artists)
    return redirect(url_for("concerts.index"))


@bp.post("/<int:concert_id>/delete")
def delete(concert_id):
    with write_record("concert", "Concert deleted.") as cursor:
        cursor.execute("DELETE FROM Concert WHERE concert_id = %s", (concert_id,))
        if not cursor.rowcount:
            raise ValueError("Concert not found. It may already have been deleted.")
    return redirect(url_for("concerts.index"))


@bp.post("/tickets/create")
def create_ticket():
    with write_record("ticket", "Ticket created.") as cursor:
        cursor.execute(
            "INSERT INTO Ticket (seat_no, purchase_date, purchase_price, user_id, concert_id) "
            "VALUES (%s, %s, %s, %s, %s)",
            ticket_form(),
        )
    return redirect(url_for("concerts.index", tab="tickets"))


@bp.post("/tickets/<int:ticket_id>/update")
def update_ticket(ticket_id):
    with write_record("ticket", "Ticket updated.") as cursor:
        cursor.execute(
            "UPDATE Ticket SET seat_no = %s, purchase_date = %s, purchase_price = %s, "
            "user_id = %s, concert_id = %s WHERE ticket_id = %s",
            (*ticket_form(), ticket_id),
        )
        require_updated(cursor, "Ticket", "ticket_id", ticket_id)
    return redirect(url_for("concerts.index", tab="tickets"))


@bp.post("/tickets/<int:ticket_id>/delete")
def delete_ticket(ticket_id):
    with write_record("ticket", "Ticket deleted.") as cursor:
        cursor.execute("DELETE FROM Ticket WHERE ticket_id = %s", (ticket_id,))
        if not cursor.rowcount:
            raise ValueError("Ticket not found. It may already have been deleted.")
    return redirect(url_for("concerts.index", tab="tickets"))
