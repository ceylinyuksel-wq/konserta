# Konserta SQL Assistant

CS306 Project Part 2, Group 16. Type a question, get a SQL query, check it and run it on MySQL.
This is a separate application from Part 1 and does not use MongoDB.

## Setup

1. Install Python 3.10+ and MySQL 8.
2. Create the database `konserta_db` by running the project's SQL script in MySQL Workbench.
3. Open `database/create_reader.sql`, replace the password and run it as root. It creates the read-only account.
4. Install the libraries: `pip install -r requirements.txt`
5. Put your OpenRouter key and database password in the SETTINGS section at the top of `main.py`,
   or copy `.env.example` to `.env` and fill it in.
6. Run `python main.py` and open http://127.0.0.1:5050

## Files

| File | Purpose | Owner |
|---|---|---|
| `main.py` | Settings, web routes, entry point | Ceylin |
| `db.py` | MySQL connection, running queries, reading the schema | Ceylin |
| `sql_guard.py` | Accepts only a single SELECT statement | Ceylin |
| `database/create_reader.sql` | Read-only MySQL account | Ceylin |
| `agent.py` + prompt file | OpenRouter agent (placeholder for now) | Artun |
| `database.sql` | Full database script (to be added) | Ilgın |
| `templates/`, `static/` | User interface (plain version for now) | Mahmut |

## How a query is kept read-only

1. `sql_guard.py` rejects anything that is not one SELECT statement.
2. `db.py` runs it in a READ ONLY transaction, with multiple statements turned off.
3. The MySQL account has only the SELECT permission.
