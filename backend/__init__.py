"""
Backend package for the MyBillTracker prototype.

This package contains the Flask application and supporting modules used to
communicate with the Congress.gov API and to persist user stances in a
SQLite database.  See `app.py` for the entrypoint.
"""

from .app import create_app  # noqa: F401