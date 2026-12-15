# Konserta – Music, Podcasts, and Concert Management Platform

CS306 Project Part 1 (Group 16) – Web application on MySQL + MongoDB.

## Database design (NoSQL)
_Member 1: `reviews` collection, document structure, why document storage fits._

## Implementation
_Member 2: Flask + Jinja + Bootstrap; MySQL via mysql-connector-python, MongoDB via PyMongo (see `db.py`)._

## Setup instructions
1. Install Python 3.10+, MySQL 8 and MongoDB (or use MongoDB Atlas).
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill in your local credentials.
4. Create the MySQL database `konserta_db` with sample data: `mysql -u root -p < database/init.sql` (re-running it resets the database)
5. Seed MongoDB: `python database/seed_mongo.py`
6. Run: `python app.py` and open http://localhost:5001 (port 5000 is taken by AirPlay on macOS)
   The dashboard shows whether both databases are connected (`/health` returns the same as JSON).

## Individual contributions
| Member | Page | Database | Other work |
|---|---|---|---|
| Member 1 | Reviews | MongoDB | seed_mongo.py, NoSQL design |
| Member 2 | Artists & Songs | MySQL | init.sql |
| Member 3 | Podcasts | MySQL | Flask skeleton, db.py, setup |
| Member 4 | Concerts & Tickets | MySQL | UI theme, final setup test |

## Project structure
```
app.py              Flask app, registers one blueprint per page
db.py               MySQL + MongoDB connection helpers
routes/             one file per page (podcasts.py = reference pattern)
templates/          base.html (layout) + one template per page
static/css/         theme
database/           init.sql (MySQL), seed_mongo.py (MongoDB)
```
