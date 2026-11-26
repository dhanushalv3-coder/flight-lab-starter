"""Reading CSV files into flight records and error messages."""
import csv
import os

from validator import validate_row, to_record


def parse_files(paths: list[str], airports: set[str]) -> tuple[list[dict], list[str]]:
    records = []
    errors = []
    seen = set()  # (flight_id, departure_datetime) of valid rows so far

    for path in paths:
        file_name = os.path.basename(path)

        # text mode handles both \n and \r\n line endings
        with open(path, encoding="utf-8-sig") as file:
            line_number = 0
            for line in file:
                line_number += 1

                # first line is the header
                if line_number == 1:
                    continue

                # skip blank lines and comment lines
                if line.strip() == "" or line.strip().startswith("#"):
                    continue

                line = line.rstrip("\r\n")

                # split the line with the csv module
                try:
                    fields = next(csv.reader([line]))
                except csv.Error:
                    fields = []

                error_code = validate_row(fields, airports)

                # duplicate check only for rows that passed the other checks
                if error_code is None:
                    record = to_record(fields)
                    key = (record["flight_id"], record["departure_datetime"])
                    if key in seen:
                        error_code = "DUPLICATE_FLIGHT"
                    else:
                        seen.add(key)
                        records.append(record)

                if error_code is not None:
                    errors.append(file_name + ":" + str(line_number) + ": " + error_code + " | " + line)

    return records, errors
