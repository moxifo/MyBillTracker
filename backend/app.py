"""
Flask application for the MyBillTracker prototype.

This module defines the web server that exposes a small set of JSON API
endpoints and serves a minimal HTML UI.  The API wraps calls to the
Congress.gov API (via `congress.py`) and stores user stances in a SQLite
database (`database.py`).

Run this module directly with Python to start a development server:

    export CONGRESS_API_KEY=your_key_here
    python backend/app.py

The application will be served at http://127.0.0.1:5000/ by default.
"""

from __future__ import annotations

import os
from typing import Dict, Any, Optional

from flask import Flask, jsonify, request, render_template, abort

from . import database
from .congress import get_recent_bills, get_bill_detail, CongressAPIError


def create_app() -> Flask:
    """Factory to create and configure the Flask app."""
    app = Flask(__name__, template_folder=os.path.join(os.path.dirname(__file__), "templates"))

    # Initialize the database.
    database.init_db()

    @app.route("/")
    def index() -> Any:
        """Render the demo home page."""
        return render_template("index.html")

    @app.route("/api/bills")
    def api_get_bills() -> Any:
        """Return a list of recent bills filtered by congress and bill type.

        Query parameters:
        - congress: integer (required)
        - bill_type: string (required, e.g. hr or s)
        - limit: integer (optional, default 10)
        """
        congress = request.args.get("congress")
        bill_type = request.args.get("bill_type")
        limit = request.args.get("limit", "10")
        if not congress or not bill_type:
            return jsonify({"error": "'congress' and 'bill_type' parameters are required"}), 400
        try:
            congress_int = int(congress)
            limit_int = int(limit)
        except ValueError:
            return jsonify({"error": "Invalid numeric parameter"}), 400

        try:
            bills = get_recent_bills(congress_int, bill_type.lower(), limit_int)
        except CongressAPIError as exc:
            return jsonify({"error": str(exc)}), 502
        return jsonify(bills)

    @app.route("/api/bills/<int:congress>/<string:bill_type>/<int:number>")
    def api_get_bill_detail(congress: int, bill_type: str, number: int) -> Any:
        """Return detailed information for a single bill."""
        try:
            result = get_bill_detail(congress, bill_type.lower(), number)
        except CongressAPIError as exc:
            return jsonify({"error": str(exc)}), 502
        return jsonify(result)

    @app.route("/api/stances", methods=["POST"])
    def api_post_stance() -> Any:
        """Record a user's support or opposition stance for a bill."""
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "JSON body required"}), 400
        user_id = data.get("user_id")
        bill_id = data.get("bill_id")
        stance = data.get("stance")
        reason = data.get("reason")
        if not user_id or not bill_id or stance not in {"support", "oppose"}:
            return jsonify({"error": "user_id, bill_id and stance ('support' or 'oppose') required"}), 400

        # Cap reason length at 140 characters.
        if reason and len(reason) > 140:
            return jsonify({"error": "Reason must be <= 140 characters"}), 400

        for session in database.get_db_session():
            new_stance = database.Stance(
                user_id=user_id,
                bill_id=bill_id,
                stance=stance,
                reason=reason,
            )
            session.add(new_stance)
            session.commit()
            break
        return jsonify({"status": "ok"})

    @app.route("/api/bills/<string:bill_id>/stances")
    def api_get_stance_counts(bill_id: str) -> Any:
        """Return aggregate support/opposition counts for a given bill."""
        support_count = 0
        oppose_count = 0
        for session in database.get_db_session():
            results = session.query(database.Stance).filter_by(bill_id=bill_id).all()
            support_count = sum(1 for s in results if s.stance == "support")
            oppose_count = sum(1 for s in results if s.stance == "oppose")
            break
        return jsonify({"bill_id": bill_id, "support": support_count, "oppose": oppose_count})

    @app.route("/api/district/<zip_code>")
    def api_get_district(zip_code: str) -> Any:
        """Resolve a ZIP code to a congressional district (stub).

        This demonstration uses a small hard‑coded mapping because external
        geocoding services such as the Google Civic Information API require
        keys not available in this environment.  Replace this stub with a
        real lookup in a production deployment.
        """
        mapping = {
            "30060": {"state": "GA", "district": "11", "rep": "Barry Loudermilk"},
            "30067": {"state": "GA", "district": "6", "rep": "Rich McCormick"},
            "20500": {"state": "DC", "district": "At-Large", "rep": "Eleanor Holmes Norton"},
        }
        info: Optional[Dict[str, Any]] = mapping.get(zip_code)
        if not info:
            return jsonify({"error": "ZIP code not found in stub mapping"}), 404
        return jsonify(info)

    return app


if __name__ == "__main__":
    # When run directly, create the app and start the development server.
    app = create_app()
    app.run(debug=True)