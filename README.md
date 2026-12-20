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
_Section written by Ilgın (Member 2)._

The app uses Flask + Jinja + Bootstrap; MySQL via mysql-connector-python and MongoDB via PyMongo (see `db.py`).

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
5. Seed MongoDB with sample reviews: `python database/seed_mongo.py` (inserts 19 reviews; re-running it resets the `reviews` collection)
6. Run: `python app.py` and open http://localhost:5001 (port 5000 is taken by AirPlay on macOS)
   The dashboard shows whether both databases are connected (`/health` returns the same as JSON).

## Individual contributions
| Member | Page | Database | Other work |
|---|---|---|---|
| Artun (Member 1) | Reviews | MongoDB | seed_mongo.py, NoSQL design |
| Ilgın (Member 2) | Artists & Songs | MySQL | init.sql, Implementation section |
| Ceylin (Member 3) | Podcasts | MySQL | Flask skeleton, db.py, setup |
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

## Testing

All screenshots are in the `screenshots/` folder. Each test shows the web
interface together with the database, so the changes can be seen in the
actual data.

### MongoDB – Reviews

| Test | What we did and what happened | Screenshots |
|---|---|---|
| Insert a new record | Added a 5★ review by Ayse Demir for the song "Sahil" using **Add Review**. A success message is shown and the new review appears at the top of the list. In Compass, the new document is found and the collection grows from 19 to 20 documents. | [UI](screenshots/01_insert_ui.png) · [Compass](screenshots/01_insert_compass.png) |
| Retrieve records | The Reviews page lists all 20 reviews ("Showing 20 review(s)"). Compass shows the same 20 documents. | [UI](screenshots/02_retrieve_ui.png) · [Compass](screenshots/02_retrieve_compass.png) |
| Search and filter | Filtering by Type = Podcast and Min. rating = 4+ returns 3 reviews. The same query in Compass (`{target_type: "podcast", rating: {$gte: 4}}`) returns the same 3 documents. | [UI](screenshots/03_search_ui.png) · [Compass](screenshots/03_search_compass.png) |
| Update a record | Changed the review's rating from 5 to 3 and edited its comment. The page shows the new values with an "edited" label. In Compass, the same document (same `_id`) has the new values and `updated_at` is filled. | [UI](screenshots/04_update_ui.png) · [Compass](screenshots/04_update_compass.png) |
| Delete a record | Clicking delete first opens a confirmation dialog. After confirming, the review disappears from the list. In Compass, the document can no longer be found and the count drops from 20 to 19. | [Confirm](screenshots/05_delete_confirm_ui.png) · [UI](screenshots/05_delete_ui.png) · [Compass](screenshots/05_delete_compass.png) |
| Submit invalid input | Submitting an empty Add Review form shows an error message under each required field (user, type, rating, comment), and nothing is saved. Compass still shows 19 documents. | [UI](screenshots/06_invalid_ui.png) · [Compass](screenshots/06_invalid_compass.png) |

### MySQL – Podcasts

The same tests on a relational page, checked in MySQL Workbench
(`konserta_db`, tables `Podcast` and `Hosts`).

| Test | What we did and what happened | Screenshots |
|---|---|---|
| Retrieve records | The Podcasts page lists the 3 sample podcasts with their hosts and episode counts. `SELECT * FROM Podcast` returns the same 3 rows. | [UI](screenshots/mysql_podcasts/1_read_ui.png) · [Workbench](screenshots/mysql_podcasts/1_read_workbench.png) |
| Search and filter | Searching for "tech" returns 1 of 3 podcasts (Tech Talk Turkiye). `WHERE title LIKE '%Tech%'` returns the same row. | [UI](screenshots/mysql_podcasts/2_search_ui.png) · [Workbench](screenshots/mysql_podcasts/2_search_workbench.png) |
| Insert a new record | Added "Test Podcast" (English) with host Sarah Collins. A success message is shown and it appears as podcast 4. In MySQL, the new row exists in `Podcast` and `Hosts` links it to host 2 (Sarah Collins). | [Form](screenshots/mysql_podcasts/3_create_form.png) · [UI](screenshots/mysql_podcasts/3_create_ui.png) · [Podcast](screenshots/mysql_podcasts/3_create_workbench_podcast.png) · [Hosts](screenshots/mysql_podcasts/3_create_workbench_hosts.png) |
| Update a record | Changed the title and description and added David Park as a second host. The list shows the new values. In MySQL, podcast 4 has the new title and `Hosts` has two rows (hosts 2 and 3). | [Form](screenshots/mysql_podcasts/4_update_form.png) · [UI](screenshots/mysql_podcasts/4_update_ui.png) · [Podcast](screenshots/mysql_podcasts/4_update_workbench_podcast.png) · [Hosts](screenshots/mysql_podcasts/4_update_workbench_hosts.png) |
| Submit invalid input | Saving with an empty title and "123" as language shows "Title is required" and "Letters only" under the fields, and nothing is saved. | [UI](screenshots/mysql_podcasts/5_validation_ui.png) |
| Delete a record | Clicking delete opens a confirmation dialog. After confirming, the podcast disappears from the list. In MySQL, both queries for podcast 4 (`Podcast` and `Hosts`) return 0 rows, so its host links were removed too. | [Confirm](screenshots/mysql_podcasts/6_delete_confirm.png) · [UI](screenshots/mysql_podcasts/6_delete_ui.png) · [Podcast](screenshots/mysql_podcasts/6_delete_workbench_podcast.png) · [Hosts](screenshots/mysql_podcasts/6_delete_workbench_hosts.png) |

## Final setup and ZIP

The extracted ZIP was checked with MySQL 8.0.28 and MongoDB 8.0.18 in fresh
test databases. Both connections, sample MySQL data, concert and ticket CRUD,
and concurrent duplicate-seat rejection passed.

1. Extract the ZIP into a new folder. Create a virtual environment, install
   `requirements.txt` and configure `.env` using `.env.example`.
2. Import `database/init.sql` into a **disposable** MySQL instance for the clean
   setup check. The script drops and recreates `konserta_db`.
3. Seed a disposable MongoDB database with `python database/seed_mongo.py`.
   The script resets the `reviews` collection and inserts 19 sample reviews.
   Run the app and open `/health` to check both database connections. Confirm
   the Concerts, Tickets and Reviews pages load their sample records.
4. Add a concert with a venue and performer. Open its Tickets tab, add a ticket,
   try the same seat again, edit and delete the ticket, and then delete the
   concert.
5. Package the source, including `.env.example`, `database/`, `routes/`,
   `templates/`, `static/` and `screenshots/`. Keep credentials, Git metadata and local
   environments outside the ZIP.
