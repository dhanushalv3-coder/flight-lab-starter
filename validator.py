"""Row validation: airport list loading, single-row checks, record building."""
import math
import re
from datetime import datetime

# patterns for the checks (fullmatch so the whole text must fit)
FLIGHT_ID_PATTERN = re.compile(r"[A-Za-z0-9]{2,8}")
AIRPORT_PATTERN = re.compile(r"[A-Z]{3}")
DATETIME_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}")


def parse_datetime(text):
    """Return a datetime object, or None if the text is not YYYY-MM-DD HH:MM."""
    # strptime alone accepts things like 2025-1-5 9:3, so check the shape first
    if DATETIME_PATTERN.fullmatch(text) is None:
        return None
    try:
        return datetime.strptime(text, "%Y-%m-%d %H:%M")
    except ValueError:
        # shape is right but the date is not real, e.g. 2025-13-40
        return None


def load_airports(path: str) -> set[str]:
    airports = set()
    with open(path, encoding="utf-8-sig") as file:
        for line in file:
            line = line.strip()
            if line == "" or line.startswith("#"):
                continue
            airports.add(line)
    return airports


def validate_row(fields: list[str], airports: set[str]) -> str | None:
    # 1. exactly 6 fields
    if len(fields) != 6:
        return "WRONG_FIELD_COUNT"

    # strip every field
    clean = []
    for field in fields:
        clean.append(field.strip())

    # 2. no empty fields
    for field in clean:
        if field == "":
            return "MISSING_FIELD"

    flight_id = clean[0]
    origin = clean[1]
    destination = clean[2]
    departure = clean[3]
    arrival = clean[4]
    price = clean[5]

    # 3. flight id
    if FLIGHT_ID_PATTERN.fullmatch(flight_id) is None:
        return "INVALID_FLIGHT_ID"

    # 4. origin
    if AIRPORT_PATTERN.fullmatch(origin) is None or origin not in airports:
        return "INVALID_ORIGIN"

    # 5. destination
    if AIRPORT_PATTERN.fullmatch(destination) is None or destination not in airports:
        return "INVALID_DESTINATION"

    # 6. origin and destination must differ
    if origin == destination:
        return "SAME_ORIGIN_DESTINATION"

    # 7. departure
    departure_time = parse_datetime(departure)
    if departure_time is None:
        return "INVALID_DEPARTURE"

    # 8. arrival
    arrival_time = parse_datetime(arrival)
    if arrival_time is None:
        return "INVALID_ARRIVAL"

    # 9. arrival must be later than departure
    if arrival_time <= departure_time:
        return "ARRIVAL_NOT_AFTER_DEPARTURE"

    # 10. price must be a finite number
    try:
        price_number = float(price)
    except ValueError:
        return "INVALID_PRICE"
    if not math.isfinite(price_number):
        return "INVALID_PRICE"

    # 11. price must be positive
    if price_number <= 0:
        return "NON_POSITIVE_PRICE"

    return None


def to_record(fields: list[str]) -> dict:
    clean = []
    for field in fields:
        clean.append(field.strip())

    record = {
        "flight_id": clean[0],
        "origin": clean[1],
        "destination": clean[2],
        "departure_datetime": clean[3],
        "arrival_datetime": clean[4],
        "price": float(clean[5]),
    }
    return record