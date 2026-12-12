"""
Blog model
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class BlogCreate(BaseModel):
    title: str
    content: str
    category: Optional[str] = "General"


class BlogDB:
    """Handles Blog document structure for MongoDB."""

    @staticmethod
    def new(title: str, content: str, category: str,
            author_id: str, author_name: str) -> dict:
        return {
            "title": title.strip(),
            "content": content.strip(),
            "category": category,
            "authorId": author_id,
            "authorName": author_name,
            "likes": [],
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow(),
        }
