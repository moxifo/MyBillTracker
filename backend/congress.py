"""
Helper functions for interacting with the Congress.gov API.

The Congress.gov API provides JSON and XML responses for many legislative
collections, including bills, summaries and member information.  At the
list level you can filter by congress (e.g., `117`) and bill type (e.g., `hr`)
using URLs like `https://api.congress.gov/v3/bill/117/hr?api_key=...`【727395892572867†L72-L74】.  At the item
level you append the bill number, for example
`https://api.congress.gov/v3/bill/117/hr/1234?api_key=...` to retrieve the
full bill record【727395892572867†L72-L74】.  Summaries can be accessed either from the bill
record or via a dedicated summaries endpoint that follows the same pattern
`/v3/summaries/{congress}/{billType}`【935048126412182†L27-L31】.

This module wraps these endpoints and returns simplified Python dictionaries
for use in the Flask API.  It does not attempt to replicate every field
available from the API.
"""

from __future__ import annotations

import os
import datetime as _dt
from typing import Any, Dict, List, Optional

import requests

BASE_URL = "https://api.congress.gov/v3"
API_KEY = os.getenv("CONGRESS_API_KEY")


class CongressAPIError(Exception):
    """Raised when the Congress.gov API returns an error or is unavailable."""
    pass


def _get_json(url: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Fetch JSON from the given URL, appending the API key.

    Args:
        url: The endpoint path (full URL).
        params: Optional query parameters.

    Returns:
        Parsed JSON response as a dictionary.

    Raises:
        CongressAPIError: If the request fails or returns a non‑200 status code.
    """
    if API_KEY is None:
        raise CongressAPIError(
            "No Congress.gov API key found. Set the CONGRESS_API_KEY environment variable."
        )

    params = params.copy() if params else {}
    # The API expects the key as the `api_key` parameter.
    params.setdefault("api_key", API_KEY)
    # Request JSON instead of the default XML.
    params.setdefault("format", "json")

    try:
        resp = requests.get(url, params=params, timeout=15)
    except requests.RequestException as exc:
        raise CongressAPIError(f"Network error contacting Congress.gov: {exc}") from exc

    if not resp.ok:
        raise CongressAPIError(
            f"Congress.gov API returned status {resp.status_code}: {resp.text[:200]}"
        )
    try:
        return resp.json()
    except ValueError as exc:
        raise CongressAPIError("Failed to parse JSON response from Congress.gov") from exc


def get_recent_bills(congress: int, bill_type: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Fetch a list of recent bills for a given congress and bill type.

    This function wraps the list level of the bill endpoint.  It filters down
    to the specified congress and bill type and returns up to `limit` bills
    ordered by update date (most recent first).  See the API documentation for
    details【727395892572867†L72-L74】.

    Args:
        congress: Numeric identifier of the congress (e.g. 118 for 2023–2024).
        bill_type: Bill type code (e.g. "hr" for House bills, "s" for Senate bills).
        limit: Maximum number of bills to return.

    Returns:
        A list of dictionaries containing minimal bill information.
    """
    url = f"{BASE_URL}/bill/{congress}/{bill_type}"
    data = _get_json(url)

    bills: List[Dict[str, Any]] = []
    for item in data.get("bills", [])[:limit]:
        bill_id = f"{item.get('congress')}-{item.get('type').lower()}-{item.get('number')}"
        latest_action = None
        la = item.get("latestAction", {})
        if la:
            latest_action = {
                "date": la.get("actionDate"),
                "text": la.get("text"),
            }
        bills.append(
            {
                "bill_id": bill_id,
                "congress": item.get("congress"),
                "type": item.get("type"),
                "number": item.get("number"),
                "title": item.get("title"),
                "update_date": item.get("updateDateIncludingText"),
                "latest_action": latest_action,
                "url": item.get("url"),
            }
        )
    return bills


def get_bill_detail(congress: int, bill_type: str, number: int) -> Dict[str, Any]:
    """Fetch detailed information for a single bill and its summary.

    Args:
        congress: Congress number.
        bill_type: Bill type code (lowercase accepted).
        number: Bill or resolution number.

    Returns:
        A dictionary with bill metadata and a single CRS summary if available.
    """
    url = f"{BASE_URL}/bill/{congress}/{bill_type}/{number}"
    data = _get_json(url)
    bill = data.get("bill")
    if not bill:
        raise CongressAPIError("Bill not found in API response")

    # Build a stable bill_id for internal use.
    bill_id = f"{bill.get('congress')}-{bill.get('type').lower()}-{bill.get('number')}"

    # Extract minimal fields.
    result: Dict[str, Any] = {
        "bill_id": bill_id,
        "congress": bill.get("congress"),
        "type": bill.get("type"),
        "number": bill.get("number"),
        "title": bill.get("title"),
        "introduced_date": bill.get("introducedDate"),
        "sponsor": bill.get("sponsor", {}),
        "cosponsors": bill.get("cosponsors", []),
        "latest_action": bill.get("latestAction", {}),
        "url": bill.get("url"),
    }

    # Try to find a summary either directly in the bill or via the summaries endpoint.
    summary_text: Optional[str] = None
    summaries = bill.get("summaries") or []
    if summaries:
        # Each summary includes actionDate and other metadata; choose the most recent.
        # The text is encoded within CDATA and may contain HTML tags【935048126412182†L85-L88】.
        sorted_summaries = sorted(
            summaries, key=lambda s: s.get("actionDate", ""), reverse=True
        )
        summary_text = sorted_summaries[0].get("text")
    else:
        # Fallback: call the summaries endpoint.  Limit results to the most recent.
        summaries_url = f"{BASE_URL}/summaries/{congress}/{bill_type}/{number}"
        try:
            sdata = _get_json(summaries_url)
            slist = sdata.get("summaries", [])
            if slist:
                sorted_s = sorted(
                    slist, key=lambda s: s.get("actionDate", ""), reverse=True
                )
                summary_text = sorted_s[0].get("text")
        except CongressAPIError:
            # Ignore summary errors; keep summary_text as None
            pass

    result["summary"] = summary_text
    return result