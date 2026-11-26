"""Running queries against the flight database."""
import math

from validator import parse_datetime

RECORD_KEYS = ["flight_id", "origin", "destination",
               "departure_datetime", "arrival_datetime", "price"]
TEXT_KEYS = ["flight_id", "origin", "destination"]
DATETIME_KEYS = ["departure_datetime", "arrival_datetime"]
NUMBER_KEYS = ["price", "min_price"]
ALLOWED_KEYS = TEXT_KEYS + DATETIME_KEYS + NUMBER_KEYS + ["sort_by", "order", "limit"]


def is_number(value):
    # bool is a subclass of int in Python, so it has to be excluded by hand
    if isinstance(value, bool):
        return False
    if not isinstance(value, (int, float)):
        return False
    return math.isfinite(value)


def is_valid_query(query):
    if not isinstance(query, dict):
        return False

    for key in query:
        value = query[key]

        if key not in ALLOWED_KEYS:
            return False

        if key in TEXT_KEYS and not isinstance(value, str):
            return False

        if key in DATETIME_KEYS:
            if not isinstance(value, str) or parse_datetime(value) is None:
                return False

        if key in NUMBER_KEYS and not is_number(value):
            return False

        if key == "sort_by":
            if not isinstance(value, str) or value not in RECORD_KEYS:
                return False

        if key == "order":
            if not isinstance(value, str) or value not in ["asc", "desc"]:
                return False

        if key == "limit":
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                return False

    # order only makes sense together with sort_by
    if "order" in query and "sort_by" not in query:
        return False

    return True


def flight_matches(flight, query):
    for key in TEXT_KEYS:
        if key in query and flight[key] != query[key]:
            return False

    # the datetime strings have a fixed format, so comparing them as text works
    if "departure_datetime" in query:
        if flight["departure_datetime"] < query["departure_datetime"]:
            return False

    if "arrival_datetime" in query:
        if flight["arrival_datetime"] > query["arrival_datetime"]:
            return False

    if "price" in query and flight["price"] > query["price"]:
        return False

    if "min_price" in query and flight["price"] < query["min_price"]:
        return False

    return True


def run_query(db: list[dict], query: dict) -> dict:
    if not is_valid_query(query):
        return {"query": query, "error": "INVALID_QUERY", "matches": []}

    matches = []
    for flight in db:
        if flight_matches(flight, query):
            matches.append(flight)

    if "sort_by" in query:
        sort_key = query["sort_by"]
        descending = query.get("order", "asc") == "desc"
        # sorted is stable, so equal values keep the database order
        matches = sorted(matches, key=lambda flight: flight[sort_key], reverse=descending)

    if "limit" in query:
        matches = matches[:query["limit"]]

    return {"query": query, "matches": matches}


def run_queries(db: list[dict], queries: dict | list) -> list[dict]:
    # a single query object is turned into a list of one
    if isinstance(queries, dict):
        queries = [queries]

    results = []
    for query in queries:
        results.append(run_query(db, query))
    return results
