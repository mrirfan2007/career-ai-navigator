"""
MongoDB connection using Motor (async driver for Python)
OOP-based database manager
"""

import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()


class Database:
    """Singleton async MongoDB client."""

    client: AsyncIOMotorClient = None
    db = None

    @classmethod
    async def connect(cls):
        uri = os.getenv("MONGO_URI")
        if not uri:
            raise RuntimeError("MONGO_URI environment variable not set")
        cls.client = AsyncIOMotorClient(uri)
        cls.db = cls.client[os.getenv("DB_NAME", "career_ai")]
        print("MongoDB connected")

    @classmethod
    async def close(cls):
        if cls.client:
            cls.client.close()
            print("MongoDB connection closed")

    @classmethod
    def get_db(cls):
        if cls.db is None:
            raise RuntimeError("Database not connected. Call connect() first.")
        return cls.db


# Convenience wrappers used by lifespan hooks in main.py
async def connect_db():
    await Database.connect()


async def close_db():
    await Database.close()


def get_db():
    return Database.get_db()
