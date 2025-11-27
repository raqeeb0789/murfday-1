import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / "fraud_cases.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Drop + recreate for easy re-runs while testing
    cur.execute("DROP TABLE IF EXISTS fraud_cases")

    cur.execute(
        """
        CREATE TABLE fraud_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT NOT NULL,
            security_identifier TEXT NOT NULL,
            masked_card TEXT NOT NULL,
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            merchant_name TEXT NOT NULL,
            location TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            transaction_category TEXT NOT NULL,
            transaction_source TEXT NOT NULL,
            security_question TEXT NOT NULL,
            security_answer TEXT NOT NULL,
            status TEXT NOT NULL,
            notes TEXT
        )
        """
    )

    # One sample fake case
    cur.execute(
        """
        INSERT INTO fraud_cases (
            user_name,
            security_identifier,
            masked_card,
            amount,
            currency,
            merchant_name,
            location,
            timestamp,
            transaction_category,
            transaction_source,
            security_question,
            security_answer,
            status,
            notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "John",                 # user_name
            "12345",                # security_identifier (fake)
            "**** **** **** 4242",  # masked_card
            1299.50,                # amount
            "USD",                  # currency
            "ABC Industries",       # merchant_name
            "Shanghai, CN",         # location
            "2025-02-14 03:27",     # timestamp (fake)
            "e-commerce",           # transaction_category
            "alibaba.com",          # transaction_source
            "What is your favorite color?",  # security_question
            "blue",                 # security_answer (lowercase)
            "pending_review",       # status
            "Initial fraud alert created.",
        ),
    )

    conn.commit()
    conn.close()
    print(f"Initialized DB at {DB_PATH}")

if __name__ == "__main__":
    init_db()
