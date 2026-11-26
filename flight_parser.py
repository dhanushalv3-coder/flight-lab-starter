"""Flight Schedule Parser and Query Tool - command-line entry point.

Run from the project folder, for example:
    python flight_parser.py -i data/db.csv -a data/airports.txt
"""
import argparse
import json
import logging
import os
import sys
from datetime import datetime

from validator import load_airports
from csv_loader import parse_files
from query import run_queries

# TODO: fill in your details: plain ASCII, no spaces or underscores.
STUDENT_ID = "241ADB049"
FIRST_NAME = "Dhanusha"
LAST_NAME = "Veliyannoor-Udhayakumar"


def make_parser():
    parser = argparse.ArgumentParser(description="Flight schedule parser and query tool")
    parser.add_argument("-i", metavar="FILE", help="parse a single CSV file")
    parser.add_argument("-d", metavar="FOLDER", help="parse every .csv file in a folder")
    parser.add_argument("-j", metavar="FILE", help="load an existing JSON database")
    parser.add_argument("-a", metavar="FILE", help="airport list file")
    parser.add_argument("-o", metavar="FILE", help="output path for the JSON database")
    parser.add_argument("-q", metavar="FILE", help="query JSON file")
    parser.add_argument("-r", metavar="FOLDER", help="folder for the response file")
    return parser


def print_error(message):
    print("Error: " + str(message), file=sys.stderr)
    return 1


def write_error_log(log_path, errors):
    logger = logging.getLogger("flight_parser")
    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))
    logger.addHandler(handler)
    try:
        for message in errors:
            logger.warning("%s", message)
    finally:
        # always remove and close the handler, even if something fails
        logger.removeHandler(handler)
        handler.close()


def read_json(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def main(argv: list[str] | None = None) -> int:
    parser = make_parser()

    # argparse calls sys.exit() on errors, but main() must return the code
    try:
        args = parser.parse_args(argv)

        sources = 0
        if args.i is not None:
            sources += 1
        if args.d is not None:
            sources += 1
        if args.j is not None:
            sources += 1

        if sources != 1:
            parser.error("exactly one of -i, -d or -j is required")
        if args.j is None and args.a is None:
            parser.error("-a is required with -i and -d")
        if args.j is not None and args.o is not None:
            parser.error("-o cannot be used with -j")
    except SystemExit as error:
        if isinstance(error.code, int):
            return error.code
        return 2

    try:
        if args.j is not None:
            # load an existing database
            db = read_json(args.j)
            if not isinstance(db, list):
                return print_error("the database must be a JSON array")
            for item in db:
                if not isinstance(item, dict):
                    return print_error("the database must contain only objects")
        else:
            # build the list of csv files
            if args.i is not None:
                if not os.path.isfile(args.i):
                    return print_error("file not found: " + args.i)
                paths = [args.i]
            else:
                if not os.path.isdir(args.d):
                    return print_error("folder not found: " + args.d)
                paths = []
                for name in sorted(os.listdir(args.d)):
                    full_path = os.path.join(args.d, name)
                    if name.endswith(".csv") and os.path.isfile(full_path):
                        paths.append(full_path)
                if len(paths) == 0:
                    return print_error("no .csv files found in " + args.d)

            airports = load_airports(args.a)
            db, errors = parse_files(paths, airports)

            # write the database
            if args.o is not None:
                db_path = args.o
            else:
                db_path = "db.json"
            with open(db_path, "w", encoding="utf-8") as file:
                json.dump(db, file, indent=2)

            # errors.log goes in the same folder as the database
            log_folder = os.path.dirname(os.path.abspath(db_path))
            write_error_log(os.path.join(log_folder, "errors.log"), errors)

            print(str(len(db)) + " valid rows, " + str(len(errors)) + " invalid rows")

        if args.q is not None:
            queries = read_json(args.q)
            if not isinstance(queries, (dict, list)):
                return print_error("the query file must contain an object or an array")

            results = run_queries(db, queries)

            now = datetime.now().strftime("%Y%m%d_%H%M")
            file_name = "response_" + STUDENT_ID + "_" + FIRST_NAME + "_" + LAST_NAME + "_" + now + ".json"
            if args.r is not None:
                folder = args.r
            else:
                folder = "."
            with open(os.path.join(folder, file_name), "w", encoding="utf-8") as file:
                json.dump(results, file, indent=2)

    except (OSError, ValueError) as error:
        # OSError: missing/unreadable files; ValueError: bad JSON or bad encoding
        return print_error(error)

    return 0


if __name__ == "__main__":
    sys.exit(main())