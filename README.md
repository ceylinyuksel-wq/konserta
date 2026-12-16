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
5. Once the reviews seed is complete, seed a fresh MongoDB database with `python database/seed_mongo.py`. The current seed is a placeholder that resets the `reviews` collection.
6. Run: `python app.py` and open http://localhost:5001 (port 5000 is taken by AirPlay on macOS)
   The dashboard shows whether both databases are connected (`/health` returns the same as JSON).

## Individual contributions
| Member | Page | Database | Other work |
|---|---|---|---|
| Member 1 | Reviews | MongoDB | seed_mongo.py, NoSQL design |
| Member 2 | Artists & Songs | MySQL | init.sql |
| Member 3 | Podcasts | MySQL | Flask skeleton, db.py, setup |
| Mahmut (Member 4) | Concerts & Tickets | MySQL | Shared navigation, modal and toast templates, setup review, delivery ZIP |

## Project structure
```
app.py              Flask app, registers one blueprint per page
db.py               MySQL + MongoDB connection helpers
routes/             one file per page (podcasts.py = reference pattern)
templates/          base.html (layout) + one template per page
static/             shared theme and modal behavior
database/           init.sql (MySQL), seed_mongo.py (MongoDB)
```

## Concerts & Tickets

Open **Concerts & Tickets** from the main navigation. The **Concerts** tab lists
concerts with their venues, performers and ticket counts. Use it to add, edit
or delete concerts and their artist lineups. Click a ticket count to open the
**Tickets** tab filtered to that concert. Tickets can be added, edited, deleted
and searched by seat, concert or buyer. MySQL allows each seat once per concert.
Remove a concert's ticket records before deleting the concert.

The shared layout is in `templates/base.html`. The modal and toast macros in
`templates/components/feedback.html` can be used from any page that extends it.

## Final setup and ZIP

The extracted ZIP was checked with MySQL 8.0.28 and MongoDB 8.0.18 in fresh
test databases. Both connections, sample MySQL data, concert and ticket CRUD,
and concurrent duplicate-seat rejection passed. MongoDB was checked with a
temporary review document. The team reviews seed is still pending.

1. Extract the ZIP into a new folder. Create a virtual environment, install
   `requirements.txt` and configure `.env` using `.env.example`.
2. Import `database/init.sql` into a **disposable** MySQL instance for the clean
   setup check. The script drops and recreates `konserta_db`.
3. Run the app and open `/health` to check both database connections. Confirm
   the Concerts and Tickets tabs load their sample records.
4. Add a concert with a venue and performer. Open its Tickets tab, add a ticket,
   try the same seat again, edit and delete the ticket, and then delete the
   concert.
5. Package the source, including `.env.example`, `database/`, `routes/`,
   `templates/` and `static/`. Keep credentials, Git metadata and local
   environments outside the ZIP.
