import os
import re
from typing import Dict, Any, Optional
from pymongo import MongoClient
from bson import ObjectId
from dotenv import load_dotenv

load_dotenv(".env.local")

MONGO_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGODB_DB", "fraud_db")
COLLECTION_NAME = os.getenv("MONGODB_COLLECTION", "fraud_cases")

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]


def _digits_only(value: str) -> str:
    """Return only the digits from a string."""
    return "".join(ch for ch in str(value) if ch.isdigit())


def serialize(doc: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not doc:
        return {}
    doc = dict(doc)
    doc["case_id"] = str(doc["_id"])
    del doc["_id"]
    return doc


def find_pending_case(user_name: str, security_identifier: str) -> Dict[str, Any]:
    user_name = (user_name or "").strip()
    spoken_code = (security_identifier or "").strip()

    print("DEBUG find_pending_case called with:",
          f"user_name={repr(user_name)} security_identifier={repr(spoken_code)}")

    spoken_digits = _digits_only(spoken_code)
    print("DEBUG spoken_digits:", repr(spoken_digits))

    # First filter by userName + pending/open (name is case-insensitive)
    query = {
        "userName": {"$regex": f"^{re.escape(user_name)}$", "$options": "i"},
        "status": {"$in": ["pending", "open"]},
    }
    print("DEBUG Mongo query (name only):", query)

    candidates = list(collection.find(query))
    print("DEBUG candidates found:", len(candidates))

    for doc in candidates:
        db_code = doc.get("securityIdentifier", "")
        db_digits = _digits_only(db_code)
        print("DEBUG checking doc:", doc)
        print("DEBUG db_digits:", repr(db_digits))

        if spoken_digits and spoken_digits == db_digits:
            print("DEBUG security code matched!")
            return serialize(doc)

    print("DEBUG no matching case after security code check")
    return {}


def update_case_status(case_id: str, status: str, outcome: str) -> Dict[str, Any]:
    print("DEBUG update_case_status called with:",
          f"case_id={repr(case_id)} status={repr(status)} outcome={repr(outcome)}")

    try:
        oid = ObjectId(case_id)
    except Exception as e:
        print("DEBUG invalid ObjectId:", e)
        return {}

    collection.update_one(
        {"_id": oid},
        {"$set": {"status": status, "outcomeNote": outcome}}
    )

    updated = collection.find_one({"_id": oid})
    print("DEBUG updated doc:", updated)
    return serialize(updated)
