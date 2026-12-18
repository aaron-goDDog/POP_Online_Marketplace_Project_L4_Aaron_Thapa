
import csv
import os
import tempfile


# ==================================================
# PROJECT AND DATA DIRECTORY
# ==================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATA_DIR = os.path.join(BASE_DIR, "data")


def get_data_path(filename):
    """Return the absolute path of a CSV file in the data directory."""

    os.makedirs(DATA_DIR, exist_ok=True)

    return os.path.join(DATA_DIR, filename)


# ==================================================
# SAFE CSV WRITING
# ==================================================

def write_csv_safely(filename, headers, records):
    """
    Write CSV records safely using a temporary file.

    The original file is replaced only after the temporary
    file has been written successfully.
    """

    file_path = get_data_path(filename)

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            newline="",
            encoding="utf-8",
            dir=DATA_DIR,
            delete=False
        ) as temp_file:

            temp_path = temp_file.name

            writer = csv.writer(temp_file)

            writer.writerow(headers)
            writer.writerows(records)

            temp_file.flush()
            os.fsync(temp_file.fileno())

        os.replace(temp_path, file_path)

    except (OSError, csv.Error):
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        raise


# ==================================================
# CSV STORAGE CLASS
# ==================================================

class CSVStorage:
    """Handle CSV reading and writing for the marketplace."""

    def read(self, filename):
        """Read all CSV records and return them as a list."""

        file_path = get_data_path(filename)

        if not os.path.exists(file_path):
            return []

        with open(
            file_path,
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.reader(file)

            return list(reader)

    def write(self, filename, headers, records):
        """Write CSV records using the safe writing function."""

        write_csv_safely(filename, headers, records)

    def append(self, filename, record):
        """Append one record to a CSV file."""

        file_path = get_data_path(filename)

        with open(
            file_path,
            "a",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)
            writer.writerow(record)
