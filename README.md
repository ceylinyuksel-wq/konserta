# Konserta – Music, Podcasts, and Concert Management Platform

CS306 Project Part 1 (Group 16) – Web application on MySQL + MongoDB.

## Database Design (NoSQL)

The NoSQL component stores **user reviews** in MongoDB.

- **Database:** `konserta`
- **Collection:** `reviews`
- **Sample data:** `python database/seed_mongo.py` (inserts 19 reviews)

### Document structure

| Field | Type | Description |
|---|---|---|
| `_id` | ObjectId | Created automatically by MongoDB |
| `user_id` | int | Refers to `Users.user_id` in MySQL |
| `user_name` | string | Copied from MySQL so the list page needs no join |
| `target_type` | string | `"song"`, `"album"` or `"podcast"` |
| `target_id` | int | Refers to `Song`, `Album` or `Podcast` in MySQL |
| `target_title` | string | Copied from MySQL |
| `rating` | int | 1 to 5 |
| `comment` | string | Required, max 1000 characters |
| `tags` | array of strings | Optional keywords, e.g. `["rock", "live"]` |
| `created_at` | datetime | When the review was written |
| `updated_at` | datetime / null | Last edit time, `null` if never edited |

### Why MongoDB for reviews?

- Reviews are flexible: a review can have any number of tags, and new fields can be added later without changing a schema.
- Each review is read and written as one document, so no joins are needed.
- Users and reviewed items still come from MySQL, so every review points to a record that really exists.

### Indexes

- `(target_type, target_id)`: find reviews of one item
- `user_id`: find reviews of one user
- `rating`: filter by minimum rating

## Implementation
_Member 2 (Ilgın): Flask + Jinja + Bootstrap; MySQL via mysql-connector-python, MongoDB via PyMongo (see `db.py`)._

- **MySQL** is used through `mysql_query()` (SELECT, returns a list of dicts) and `get_mysql()` (cursor and transaction for INSERT/UPDATE/DELETE). Every request opens one connection, which is closed automatically at the end of the request. All queries use `%s` placeholders, so user input never goes into the SQL text.
- **MongoDB** is used through `get_mongo_db()`, which returns the shared `konserta` database (`reviews` collection). It is only used by the Reviews page.
- **Connection settings** come from `.env` (`MYSQL_*`, `MONGO_URI`, `MONGO_DATABASE`). The dashboard and `/health` show whether both databases are reachable.
- **Writes** that touch several tables (for example a song with its performers and genres) run in one transaction: if one statement fails, everything is rolled back.
- **Validation** is done in the browser (required fields, lengths, number and date inputs) and again on the server, so invalid forms are rejected with a message.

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
| Ilgın (Member 2) | Artists & Songs | MySQL | init.sql, Implementation section |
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

## Artists & Songs

Open **Artists & Songs** from the main navigation. The **Songs** tab lists
songs with their main and featured artists, album, genres, length and release
date. Songs can be searched by title, artist or album, filtered by genre, and
added, edited or deleted together with their performers and genres. The
**Artists** tab lists artists with their record label and number of songs. It
can be searched by name, biography or label, filtered by label, and artists can
be added, edited or deleted. A song needs a title and a duration in seconds;
an artist cannot be both main and featured on the same song. Deleting a song or
an artist also removes its links (performers, genres, concert lineups); the
other records stay.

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
