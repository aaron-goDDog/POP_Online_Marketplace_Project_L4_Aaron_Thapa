import csv
import os


class CSVStorage:

    @staticmethod
    def read(filename):
        try:
            with open(filename, "r", newline="", encoding="utf-8") as file:
                return list(csv.DictReader(file))

        except FileNotFoundError:
            return []

    @staticmethod
    def write(filename, headers, rows):
        temporary_file = filename + ".tmp"

        with open(temporary_file, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

        os.replace(temporary_file, filename)

    @staticmethod
    def append(filename, headers, row):
        file_exists = os.path.exists(filename)

        with open(filename, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=headers)

            if not file_exists or os.path.getsize(filename) == 0:
                writer.writeheader()

            writer.writerow(row)