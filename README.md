# MyBillTracker

This repository contains a **minimal working prototype** of **MyBillTracker**, an
educational civic‑tech app that allows users to discover, read and respond to
legislation currently moving through the U.S. Congress.  The goal of this
prototype is to demonstrate how the core features outlined in the project
specification can be implemented using open‑source tools and publicly
available data.  It is **not** a production‑ready application and does not
include a polished mobile interface or a fully fleshed out backend.  Instead,
it provides a solid starting point for teams participating in the Congressional
App Challenge who wish to take the idea further.

## Features implemented

This prototype implements the following high‑level features from the
specification:

1. **Bill feed** – fetches recently updated bills for a given congress and bill
   type from the [Congress.gov API](https://api.congress.gov).  At the list
   level the Congress.gov API allows you to filter by **congress** and **bill
   type**: `https://api.congress.gov/v3/bill/{congress}/{billType}?api_key=...`.  The
   sample endpoint `/api/bills` in this prototype proxies to that URL and
   returns the first page of results as JSON.

2. **Bill details** – retrieves a specific bill by number and returns its
   metadata and summary.  According to the official documentation, an
   individual bill can be retrieved at
   `https://api.congress.gov/v3/bill/{congress}/{billType}/{billNumber}?api_key=...`
   and the summaries endpoint can be filtered similarly.  The
   `/api/bills/<congress>/<bill_type>/<bill_number>` route in this
   implementation demonstrates how to call these endpoints and merge the
   summary into the response.

3. **Support/Oppose stances** – allows a user to record whether they support
   or oppose a bill.  Since this is a prototype, stances are stored in a
   lightweight SQLite database using SQLAlchemy.  The `/api/stances` route
   accepts a JSON payload with the user ID, bill ID, stance and optional
   reason; a separate endpoint returns aggregate counts by bill.  In
   production you would likely want to gate stances by district and apply
   rate‑limiting to avoid spam.

4. **Minimal district lookup stub** – resolves a ZIP code to a congressional
   district.  The specification mentions auto‑detecting the user’s U.S.
   representative and senators, which normally requires calling the Google
   Civic Information API or another geocoding service.  Since keys to those
   services are not available here, this prototype includes a stub that
   returns a hard‑coded district for demonstration.

This project **does not** implement the mobile UI (SwiftUI or React Native)
described in the specification.  Building a polished cross‑platform user
interface would require additional tooling not present in this environment.
Instead, a simple HTML page served from the Flask backend shows how the JSON
API can be consumed in a browser.

## Getting started

### Prerequisites

- **Python 3.10+**
- **pip** for installing dependencies
- A valid **Congress.gov API key**.  You can sign up for an API key at
  <https://api.congress.gov> (see the Library of Congress blog post for
  details).  Set the key in an environment
  variable named `CONGRESS_API_KEY` before running the application.

### Installation

1. Install the required Python packages:

   ```bash
   pip install -r requirements.txt
   ```

2. Export your Congress.gov API key:

   ```bash
   export CONGRESS_API_KEY="enter your key here"
   ```

3. Run the application:

   ```bash
   python backend/app.py
   ```

   This starts a development server at `http://127.0.0.1:5000/`.

4. Navigate to `http://127.0.0.1:5000/` in your browser to see the demo UI.

## Project structure

```
mybilltracker/
├── backend/
│   ├── __init__.py
│   ├── app.py            # Flask application with API routes
│   ├── database.py       # SQLAlchemy models and session
│   ├── congress.py       # Helper functions to call Congress.gov API
│   └── templates/
│       └── index.html    # Minimal UI demonstrating the bill feed
├── requirements.txt      # Python dependencies
└── README.md             # You are here
```

## Extending this prototype

* Replace the district lookup stub with a real call to the Google Civic
  Information API or another geocoding service.
* Add endpoints and database tables for members, votes, topics and saved
  bills.  Congress.gov provides endpoints for members and House roll call
  votes; these could be integrated in the same way
  as the bill and summary endpoints.
* Implement a mobile front end using **React Native** or **SwiftUI**.  The
  JSON API served here should make it easy to connect a mobile client.

