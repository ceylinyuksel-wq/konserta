"""Member 1: creates the MongoDB collection(s) and inserts sample reviews.

Run:  python database/seed_mongo.py
Reads MONGO_URI / MONGO_DATABASE from .env (same as the app).
"""
import os
import sys

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
db = client[os.getenv("MONGO_DATABASE", "konserta")]

# TODO (Member 1): final document structure + 15-20 sample reviews
db.reviews.drop()
db.reviews.insert_many([
    # {"target_type": "song", "target_id": 1, "user_id": 3, "rating": 5,
    #  "text": "...", "tags": ["chill"], "created_at": datetime.utcnow()},
])
print(f"Inserted {db.reviews.count_documents({})} reviews.")
