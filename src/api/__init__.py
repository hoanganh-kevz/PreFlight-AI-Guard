"""Điểm chạy tương thích: uvicorn src.api:app."""

from src.api.app import app

__all__ = ["app"]
