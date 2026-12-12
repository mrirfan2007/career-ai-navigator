"""
Run once to create admin user:
  python create_admin.py
"""
import asyncio
from passlib.context import CryptContext
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os

load_dotenv()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def main():
    client = AsyncIOMotorClient(os.getenv("MONGO_URI"))
    db = client[os.getenv("DB_NAME", "career_ai")]
    email = "admin@careerai.com"
    password = "Admin@1234"
    existing = await db["users"].find_one({"email": email})
    if existing:
        print(f"Admin already exists: {email}")
        return
    hashed = pwd_context.hash(password)
    await db["users"].insert_one({
        "name": "Admin", "email": email, "password": hashed,
        "role": "admin", "profileImage": "", "suspended": False,
        "loginCount": 0, "lastLogin": None,
        "settings": {"ats": True, "skillGap": True, "emailNotify": True},
        "createdAt": datetime.utcnow(), "updatedAt": datetime.utcnow()
    })
    print(f"✅ Admin created!\n📧 Email: {email}\n🔑 Password: {password}")
    client.close()

asyncio.run(main())
