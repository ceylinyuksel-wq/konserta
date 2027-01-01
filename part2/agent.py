"""AI agent: natural language -> SQL.   Owner: Artun (Member 1)

PLACEHOLDER. main.py already calls generate_sql(), so only this file (and the
prompt file) has to be written. Keep the function name, arguments and return
format; the rest is up to you.
"""


class AgentError(Exception):
    """API or model problem, with a message that can be shown to the user."""


def generate_sql(question, schema, api_key, model):
    """Translate one question into one SELECT query. Must not execute it.

    question  text typed by the user
    schema    CREATE TABLE statements of the database (from db.get_schema())
    api_key, model   from the settings at the top of main.py

    Return one of:
        {"type": "sql",     "text": "SELECT ..."}   plain SQL, no Markdown fences
        {"type": "message", "text": "I can only read data."}
            for requests to change data or questions the database cannot answer

    Raise AgentError("short message") if the key is wrong, the model is busy,
    the request times out or the reply is empty.
    """
    raise AgentError("The agent is not connected yet. You can still type SQL by hand.")
