"""Database connections for Konserta.

MySQL  -> relational data (artists, songs, podcasts, concerts ...)
MongoDB -> NoSQL component (reviews)

Usage in a route:
    from db import mysql_query, mysql_execute, get_mongo_db

    rows = mysql_query("SELECT * FROM Podcast WHERE title LIKE %s", ("%rock%",))
    new_id = mysql_execute("INSERT INTO Podcast (title) VALUES (%s)", ("My Show",))
    reviews = get_mongo_db()["reviews"].find({"rating": {"$gte": 4}})
"""
import os

import mysql.connector
from flask import g
from pymongo import MongoClient

_mongo_client = None


# ---------------------------------------------------------------- MySQL ----
def get_mysql():
    """One MySQL connection per request, closed automatically at the end."""
    if "mysql" not in g:
        g.mysql = mysql.connector.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.getenv("MYSQL_USER", "root"),
            password=os.getenv("MYSQL_PASSWORD", ""),
            database=os.getenv("MYSQL_DATABASE", "konserta_db"),
            charset="utf8mb4",
            collation="utf8mb4_unicode_ci",
        )
    return g.mysql


def close_mysql(_exc=None):
    conn = g.pop("mysql", None)
    if conn is not None:
        conn.close()


def mysql_query(sql, params=()):
    """SELECT -> list of dicts."""
    cur = get_mysql().cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        cur.close()


def mysql_execute(sql, params=()):
    """INSERT / UPDATE / DELETE -> commits, returns lastrowid (for INSERT)."""
    conn = get_mysql()
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


# -------------------------------------------------------------- MongoDB ----
def get_mongo_db():
    """Shared MongoClient (thread-safe), returns the Konserta database."""
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = MongoClient(
            os.getenv("MONGO_URI", "mongodb://localhost:27017"),
            serverSelectionTimeoutMS=3000,
        )
    return _mongo_client[os.getenv("MONGO_DATABASE", "konserta")]


# --------------------------------------------------------------- health ----
def check_connections():
    """Used by /health and the dashboard to show both DBs are reachable."""
    status = {}
    try:
        mysql_query("SELECT 1")
        status["mysql"] = "connected"
    except Exception as e:  # noqa: BLE001
        status["mysql"] = f"error: {e}"
    try:
        get_mongo_db().command("ping")
        status["mongodb"] = "connected"
    except Exception as e:  # noqa: BLE001
        status["mongodb"] = f"error: {e}"
    return status


def init_app(app):
    app.teardown_appcontext(close_mysql)
