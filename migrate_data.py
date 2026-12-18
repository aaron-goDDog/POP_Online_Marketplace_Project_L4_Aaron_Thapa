
import csv
import os

# Old TXT file and its new CSV column headings.
FILES = {
    "users": [
        "user_id", "username", "password", "role", "status"
    ],
    "products": [
        "product_id", "name", "category", "price",
        "stock", "seller_username", "description"
    ],
    "categories": ["category"],
    "carts": ["username", "product_id", "quantity"],
    "orders": [
        "order_id", "customer_username", "product_id",
        "product_name", "category", "seller_name",
        "quantity", "price", "subtotal", "status"
    ],
    "payments": [
        "order_id", "customer_username", "method",
        "amount", "status"
    ],
    "reviews": [
        "product_id", "username", "rating", "comment"
    ],
    "complaints": [
        "complaint_id", "username", "subject",
        "message", "status"
    ]
}


def migrate_file(name, headers):
    old_file = name + ".txt"
    new_file = name + ".csv"

    if not os.path.exists(old_file):
        print("Skipping missing file:", old_file)
        return

    if os.path.exists(new_file):
        print("CSV already exists; not overwriting:", new_file)
        return

    rows = []

    with open(old_file, "r", newline="", encoding="utf-8") as file:
        for line in file:
            values = line.rstrip("\n").split("|")

            # Handle older product records.
            if name == "products" and len(values) == 6:
                values.append("No description provided.")
            elif name == "products" and len(values) == 8:
                values = values[:7]

            # Older order records did not always contain status.
            if name == "orders" and len(values) == 9:
                values.append("Placed")

            # Categories were previously stored one per line.
            if name == "categories":
                values = [line.strip()]

            if len(values) == len(headers):
                rows.append(values)
            elif line.strip():
                print("Skipped invalid record in", old_file)

    with open(new_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)

    print("Migrated", old_file, "to", new_file)


for filename, columns in FILES.items():
    migrate_file(filename, columns)

print("\nMigration finished. Check the CSV files before continuing.")
