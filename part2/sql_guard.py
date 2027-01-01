"""Read-only check: accepts exactly one SELECT statement, rejects the rest.

How it works:
1. Strings, `quoted names` and comments are blanked out, so a word like
   'delete' inside a text value is not mistaken for a command.
2. Only one statement is allowed (a semicolon may appear only at the end).
3. The statement must start with SELECT, or be WITH ... SELECT.
4. SELECT forms that write files or lock rows are rejected.

This is one of three layers: the MySQL account has only SELECT permission,
and db.py runs every query in a READ ONLY transaction.
"""
import re

MAX_LENGTH = 20_000

# Alternatives are tried in this order at every position.
TOKENS = re.compile(
    r"""
      (?P<string>'(?:[^'\\]|\\.|'')*' | "(?:[^"\\]|\\.|"")*")
    | (?P<name>`(?:[^`]|``)*`)
    | (?P<exec>/\*[!+])                         # MySQL runs the text in /*! ... */
    | (?P<comment>/\*.*?\*/ | --(?=\s|$)[^\n]* | \#[^\n]*)
    | (?P<unclosed>['"`] | /\*)
    """,
    re.VERBOSE | re.DOTALL,
)

COMMANDS = {
    "INSERT", "UPDATE", "DELETE", "REPLACE", "DROP", "ALTER", "CREATE",
    "TRUNCATE", "RENAME", "GRANT", "REVOKE", "SET", "CALL", "LOAD", "LOCK",
    "UNLOCK", "USE", "DO", "HANDLER", "MERGE", "START", "BEGIN", "COMMIT",
    "ROLLBACK", "PREPARE", "EXECUTE", "SHOW", "DESCRIBE", "DESC", "EXPLAIN",
}


class UnsafeQueryError(Exception):
    """The query is not a single read-only SELECT statement."""


def _blank(match):
    kind = match.lastgroup
    if kind == "exec":
        raise UnsafeQueryError("Special comments (/*! ... */ or /*+ ... */) are not allowed.")
    if kind == "unclosed":
        raise UnsafeQueryError("The query has a quote or comment that is never closed.")
    return {"string": " '' ", "name": " x ", "comment": " "}[kind]


def _main_command(text):
    """First SELECT / UPDATE / DELETE ... outside parentheses after WITH."""
    depth = 0
    for token in re.findall(r"[()]|\w+", text):
        if token == "(":
            depth += 1
        elif token == ")":
            depth -= 1
        elif depth == 0 and token.upper() in {"SELECT", "TABLE", "VALUES"} | COMMANDS:
            return token.upper()
    return ""


def check_select(sql):
    """Return the query if it is safe to run, or raise UnsafeQueryError."""
    sql = sql.strip()
    if not sql:
        raise UnsafeQueryError("The SQL editor is empty.")
    if len(sql) > MAX_LENGTH:
        raise UnsafeQueryError("The query is too long.")

    text = TOKENS.sub(_blank, sql).strip()
    text = re.sub(r"[;\s]+$", "", text)
    if ";" in text:
        raise UnsafeQueryError("Only one statement can be run at a time.")

    first = re.match(r"[\s(]*(\w+)", text)
    command = first.group(1).upper() if first else ""
    if command == "WITH":
        command = _main_command(text[first.end():])
    if command in COMMANDS:
        raise UnsafeQueryError(
            f"{command} is not allowed. This application only runs SELECT queries.")
    if command != "SELECT":
        raise UnsafeQueryError("Only SELECT queries can be run.")

    if re.search(r"\bINTO\b", text, re.I):
        raise UnsafeQueryError("SELECT ... INTO is not allowed.")
    if re.search(r"\bFOR\s+(UPDATE|SHARE)\b|\bLOCK\s+IN\s+SHARE\s+MODE\b", text, re.I):
        raise UnsafeQueryError("Locking reads (FOR UPDATE / FOR SHARE) are not allowed.")
    return sql
