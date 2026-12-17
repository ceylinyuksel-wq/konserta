"""
Konserta | CS306 Project Part 1 | Group 16
seed_mongo.py - MongoDB (NoSQL) component: user reviews

Creates the `reviews` collection in the `konserta` database and fills it
with sample documents. Safe to run again: the collection is dropped and
recreated every time.

Run:
    pip install pymongo
    python database/seed_mongo.py

Connection string is read from the MONGO_URI environment variable
(default: mongodb://localhost:27017). Do not put real passwords in this file.

Document structure (one document = one review):
    {
        _id:          ObjectId   (created by MongoDB)
        user_id:      int        -> Users.user_id in MySQL
        user_name:    str        (copied from MySQL so the list page needs no join)
        target_type:  str        "song" | "album" | "podcast"
        target_id:    int        -> Song.song_id / Album.album_id / Podcast.podcast_id
        target_title: str        (copied from MySQL)
        rating:       int        1..5
        comment:      str
        tags:         [str]      optional keywords, may be empty
        created_at:   datetime
        updated_at:   datetime or None (None = never edited)
    }
"""

import os
from datetime import datetime

from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING

load_dotenv()  # reads MONGO_URI / MONGO_DATABASE from .env, like the app

# Same settings as db.py so the app and the seed use the same database
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("MONGO_DATABASE", "konserta")
COLLECTION_NAME = "reviews"


def review(user_id, user_name, target_type, target_id, target_title,
           rating, comment, tags, created_at, updated_at=None):
    return {
        "user_id": user_id,
        "user_name": user_name,
        "target_type": target_type,
        "target_id": target_id,
        "target_title": target_title,
        "rating": rating,
        "comment": comment,
        "tags": tags,
        "created_at": created_at,
        "updated_at": updated_at,
    }


# IDs and titles match the sample data in database/init.sql
SAMPLE_REVIEWS = [
    # ---- songs ----
    review(1, "Ayse Demir", "song", 1, "Gece Yolcusu", 5,
           "My favourite night drive song. Selin's voice is amazing.",
           ["calm", "vocals"], datetime(2026, 11, 2, 21, 10)),
    review(1, "Ayse Demir", "song", 10, "Morning Coffee", 4,
           "Perfect for starting the day, a bit short though.",
           ["acoustic", "morning"], datetime(2026, 11, 20, 8, 5)),
    review(2, "Mehmet Kaya", "song", 13, "Kalbimin Sesi", 5,
           "Beautiful lyrics, I have it on repeat.",
           ["folk", "lyrics"], datetime(2026, 10, 14, 22, 40)),
    review(3, "John Smith", "song", 7, "Electric Dreams", 5,
           "Great energy, DJ Kaan's part is the highlight.",
           ["electronic", "energetic"], datetime(2026, 11, 8, 18, 30)),
    review(3, "John Smith", "song", 14, "Run Away", 3,
           "Good beat but the chorus gets repetitive.",
           ["hip-hop"], datetime(2026, 12, 1, 17, 15),
           datetime(2026, 12, 3, 9, 0)),
    review(4, "Emma Brown", "song", 4, "City Lights", 4,
           "Classic indie rock sound, love the guitar riff.",
           ["rock", "guitar"], datetime(2026, 9, 28, 22, 0)),
    review(5, "Lena Mueller", "song", 9, "Digital Love", 4,
           "Catchy synths, nice collaboration with Neon Pulse.",
           ["electronic", "synth"], datetime(2026, 12, 5, 13, 20)),
    review(6, "Pierre Dubois", "song", 6, "Neon Rain", 2,
           "Not really my style, the mix feels too busy.",
           [], datetime(2026, 11, 28, 20, 0)),
    review(7, "Zeynep Arslan", "song", 2, "Yildizlar Altinda", 5,
           "So relaxing, I listen to it every morning.",
           ["calm", "pop"], datetime(2026, 12, 10, 9, 40)),
    review(8, "Can Yildiz", "song", 12, "Summer Haze", 4,
           "Feels like summer even in December.",
           ["pop", "summer"], datetime(2026, 12, 12, 23, 20)),
    review(8, "Can Yildiz", "song", 13, "Kalbimin Sesi", 3,
           "Nice song but I prefer Elif Su's older work.",
           ["folk"], datetime(2026, 12, 14, 23, 30)),

    # ---- albums ----
    review(4, "Emma Brown", "album", 2, "City Lights", 5,
           "Every track is strong, best album of 2023 for me.",
           ["rock", "must-listen"], datetime(2026, 10, 5, 21, 45)),
    review(7, "Zeynep Arslan", "album", 1, "Gece Yolcusu", 4,
           "Great Turkish pop album, Sahil is underrated.",
           ["pop"], datetime(2026, 12, 11, 10, 0)),
    review(5, "Lena Mueller", "album", 3, "Electric Dreams", 5,
           "A complete synthwave journey from start to end.",
           ["electronic", "must-listen"], datetime(2026, 11, 18, 14, 10),
           datetime(2026, 11, 19, 11, 30)),
    review(6, "Pierre Dubois", "album", 4, "Acoustic Mornings", 4,
           "Warm and simple, great for a quiet weekend.",
           ["acoustic", "jazz"], datetime(2026, 11, 30, 10, 25)),

    # ---- podcasts ----
    review(1, "Ayse Demir", "podcast", 1, "Tech Talk Turkiye", 5,
           "The AI episode was very informative.",
           ["technology", "ai"], datetime(2026, 2, 1, 19, 0)),
    review(2, "Mehmet Kaya", "podcast", 1, "Tech Talk Turkiye", 3,
           "Interesting topics but episodes are too long.",
           ["technology"], datetime(2026, 3, 3, 20, 15)),
    review(4, "Emma Brown", "podcast", 2, "History Unwrapped", 5,
           "Great storytelling, the Constantinople episode was my favourite.",
           ["history", "storytelling"], datetime(2026, 3, 1, 18, 45)),
    review(3, "John Smith", "podcast", 3, "Music Minds", 4,
           "Nice behind-the-scenes look at music production.",
           ["music", "interview"], datetime(2026, 4, 2, 16, 30)),
]


def main():
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]

    # start from a clean collection every time
    db.drop_collection(COLLECTION_NAME)
    reviews = db[COLLECTION_NAME]

    result = reviews.insert_many(SAMPLE_REVIEWS)

    # indexes for the filters used on the Reviews page
    reviews.create_index([("target_type", ASCENDING), ("target_id", ASCENDING)])
    reviews.create_index([("user_id", ASCENDING)])
    reviews.create_index([("rating", DESCENDING)])

    print(f"Inserted {len(result.inserted_ids)} reviews into "
          f"{DB_NAME}.{COLLECTION_NAME}")
    client.close()


if __name__ == "__main__":
    main()
