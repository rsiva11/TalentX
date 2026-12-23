"""Database-layer access to the existing MongoDB connection manager."""
from app.core.database import (
    check_database_health, close_db, connect_db, get_database,
)
 
__all__ = ["connect_db", "close_db", "get_database", "check_database_health"]
