"""MySQL access for the SQL Assistant. Everything here only reads data."""
import datetime
import re
import time
from decimal import Decimal

import mysql.connector
from mysql.connector import errorcode
from mysql.connector.constants import ClientFlag

MAX_ROWS = 1000          # the page shows at most this many rows
QUERY_TIMEOUT_MS = 10_000


class DatabaseError(Exception):
    """A database problem with a message that can be shown to the user."""


def readable(e):
    """MySQL error -> short message for the user."""
    if e.errno in (errorcode.ER_ACCESS_DENIED_ERROR, errorcode.ER_DBACCESS_DENIED_ERROR):
        return "MySQL refused the login. Check the database user, password and name in main.py."
    if e.errno == errorcode.ER_BAD_DB_ERROR:
        return "The database was not found. Run the SQL script first."
    if e.errno == errorcode.ER_QUERY_TIMEOUT:
        return f"The query was stopped after {QUERY_TIMEOUT_MS // 1000} seconds."
    if e.errno in (2002, 2003, 2005, 2006, 2013, 2055):
        return "Could not reach MySQL. Is the server running?"
    return f"MySQL error {e.errno}: {e.msg}"


def to_json(value):
    """DECIMAL, DATE, TIME ... -> something JSON can carry."""
    if value is None or isinstance(value, (int, float, str)):
        return value
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", errors="replace")
    if isinstance(value, (Decimal, datetime.date, datetime.time, datetime.timedelta)):
        return str(value)
    return str(value)


class Database:
    def __init__(self, host, port, user, password, name):
        self.name = name
        self.user = user
        self.settings = dict(
            host=host, port=port, user=user, password=password, database=name,
            charset="utf8mb4", collation="utf8mb4_unicode_ci",
            connection_timeout=5,
            # The server refuses "SELECT 1; DROP ..." even if our check missed it
            client_flags=[-ClientFlag.MULTI_STATEMENTS],
        )

    def _connect(self):
        if self.user.lower() == "root":
            raise DatabaseError("Do not use root. Use the read-only account in main.py.")
        return mysql.connector.connect(**self.settings)

    def run_select(self, sql):
        """Run one query that sql_guard has already accepted."""
        conn = None
        try:
            conn = self._connect()
            cur = conn.cursor()
            cur.execute(f"SET SESSION MAX_EXECUTION_TIME = {QUERY_TIMEOUT_MS}")
            cur.execute("START TRANSACTION READ ONLY")
            started = time.perf_counter()
            cur.execute(sql)
            rows = cur.fetchmany(MAX_ROWS + 1)
            elapsed = round((time.perf_counter() - started) * 1000)
            return {
                "columns": list(cur.column_names),
                "rows": [[to_json(v) for v in row] for row in rows[:MAX_ROWS]],
                "truncated": len(rows) > MAX_ROWS,
                "elapsed_ms": elapsed,
            }
        except mysql.connector.Error as e:
            raise DatabaseError(readable(e)) from e
        finally:
            self._close(conn)

    def get_schema(self):
        """CREATE TABLE statements of all tables, as one text for the agent."""
        conn = None
        try:
            conn = self._connect()
            cur = conn.cursor(buffered=True)
            cur.execute("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'")
            tables = [row[0] for row in cur.fetchall()]
            statements = []
            for table in tables:
                cur.execute(f"SHOW CREATE TABLE `{table}`")
                statements.append(cur.fetchone()[1])
            return "\n\n".join(statements)
        except mysql.connector.Error as e:
            raise DatabaseError(readable(e)) from e
        finally:
            self._close(conn)

    def check_read_only(self):
        """Raise DatabaseError if the account can do more than SELECT."""
        conn = None
        try:
            conn = self._connect()
            cur = conn.cursor(buffered=True)
            cur.execute("SHOW GRANTS")
            for (grant,) in cur.fetchall():
                match = re.match(r"GRANT (.+?) ON ", grant)
                if (not match or match.group(1) not in ("USAGE", "SELECT")
                        or "WITH GRANT OPTION" in grant):
                    raise DatabaseError(
                        f"WARNING: the account {self.user} is not read-only ({grant})")
        except mysql.connector.Error as e:
            raise DatabaseError(readable(e)) from e
        finally:
            self._close(conn)

    @staticmethod
    def _close(conn):
        if conn is not None:
            try:
                conn.disconnect()   # also drops rows that were not read
            except mysql.connector.Error:
                pass
