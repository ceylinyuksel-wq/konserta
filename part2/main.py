"""Konserta SQL Assistant - CS306 Project Part 2 (Group 16)

Start the application with:  python main.py
"""
import os

from dotenv import load_dotenv

load_dotenv()  # optional: values in a local .env file replace the ones below

# =====================================================================
#  SETTINGS - put your own values here (or in .env, see .env.example)
#  Never commit or submit a real API key or password.
# =====================================================================
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "YOUR_OPENROUTER_API_KEY")
MODEL_NAME = "nvidia/nemotron-3-ultra-550b-a55b:free"      # any model name from openrouter.ai/models

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "konserta_reader")   # SELECT-only account
DB_PASSWORD = os.getenv("DB_PASSWORD", "YOUR_DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME", "konserta_db")

APP_PORT = int(os.getenv("APP_PORT", "5050"))
# =====================================================================

from flask import Flask, jsonify, render_template, request  # noqa: E402

import agent  # noqa: E402
from db import Database, DatabaseError  # noqa: E402
from sql_guard import UnsafeQueryError, check_select  # noqa: E402

app = Flask(__name__)
database = Database(DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME)


def read_field(name):
    """Text of one field in the JSON body, or "" if it is missing."""
    body = request.get_json(silent=True)
    value = body.get(name) if isinstance(body, dict) else None
    return value.strip() if isinstance(value, str) else ""


def error(message):
    return jsonify(ok=False, message=message)


@app.get("/")
def index():
    return render_template("index.html", model=MODEL_NAME, database=DB_NAME)


@app.post("/api/generate")
def generate():
    """Question -> SQL. The query is only returned, never executed here."""
    question = read_field("question")
    if not question:
        return error("Please type a question first.")
    try:
        reply = agent.generate_sql(
            question, database.get_schema(), OPENROUTER_API_KEY, MODEL_NAME
        )
    except DatabaseError as e:
        return error(str(e))
    except agent.AgentError as e:
        return error(str(e))

    if reply["type"] == "message":      # e.g. "I can only read data."
        return error(reply["text"])
    try:
        check_select(reply["text"])
    except UnsafeQueryError as e:
        return error(f"The agent did not return a valid SELECT query. {e}")
    return jsonify(ok=True, sql=reply["text"])


@app.post("/api/run")
def run():
    """Runs the query in the editor. Called only by the Run button."""
    try:
        sql = check_select(read_field("sql"))
        return jsonify(ok=True, **database.run_select(sql))
    except (UnsafeQueryError, DatabaseError) as e:
        return error(str(e))


@app.errorhandler(Exception)
def unexpected_error(e):
    """Last resort: the page gets a readable message instead of a crash."""
    code = getattr(e, "code", 500)
    if code == 500:
        app.logger.exception("Unexpected error")
        return error("Something went wrong. See the terminal for details."), 500
    return error(str(e)), code


def main():
    try:
        database.check_read_only()
        print(f"MySQL: connected to {DB_NAME} as {DB_USER} (read-only)")
    except DatabaseError as e:
        print(f"MySQL: {e}")
    print(f"Model: {MODEL_NAME}")
    print(f"Open http://127.0.0.1:{APP_PORT} in your browser (Ctrl+C to stop)")
    app.run(host="127.0.0.1", port=APP_PORT, debug=False)


if __name__ == "__main__":
    main()
