import os
import sqlite_utils


class MemoryStore:
    def __init__(self, db_path="clark_memory.db"):
        """
        Initialize SQLite-backed memory store.
        Creates a 'facts' table if not exists with columns:
         - id (primary key)
         - user (identifier)
         - key (fact category)
         - value (fact data)
        """
        self.db = sqlite_utils.Database(db_path)
        self.db["facts"].create({
            "id": int,
            "user": str,
            "key": str,
            "value": str,
        }, pk="id", if_not_exists=True)

    def save_fact(self, user: str, key: str, value: str) -> None:
        """
        Save a fact for a given user and key.
        """
        self.db["facts"].insert({"user": user, "key": key, "value": value})

    def get_facts(self, user: str, key: str = None) -> list:
        """
        Retrieve facts for a user.
        Optionally filter by key.
        """
        rows = self.db["facts"].rows_where("user=:user", {"user": user})
        if key:
            rows = (r for r in rows if r["key"] == key)
        return list(rows)

    def clear_facts(self, user: str, key: str = None) -> None:
        """
        Clear facts for a user.
        If key is provided, clear only those facts.
        """
        if key:
            self.db["facts"].delete_where("user=:user and key=:key", {"user": user, "key": key})
        else:
            self.db["facts"].delete_where("user=:user", {"user": user})
