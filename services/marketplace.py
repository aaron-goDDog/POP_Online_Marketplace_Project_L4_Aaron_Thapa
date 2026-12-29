from abc import ABC, abstractmethod
import csv
import math
import os

from models.user import Customer, Seller, Admin
from models.product import Product
from models.cart import Cart, CartItem

from services.order_service import OrderService
from services.report_service import ReportService
from services.auth import (
    hash_password, verify_password, is_hashed,
    validate_password_strength, migrate_if_plaintext
)
from storage.csv_storage import write_csv_safely, get_data_path

MAX_LOGIN_ATTEMPTS = 3


def clean_field(value):
    """Remove surrounding whitespace and normalise newlines."""
    return str(value).replace("\r", " ").replace("\n", " ").strip()


def get_positive_integer(prompt, allow_zero=False):
    """Read a positive whole number, optionally allowing zero."""
    try:
        number = int(input(prompt))
        if number < 0 or (number == 0 and not allow_zero):
            print("Please enter a valid positive number.")
            return None
        return number
    except ValueError:
        print("Please enter a whole number.")
        return None


def get_positive_float(prompt):
    """Read a positive decimal number."""
    try:
        number = float(input(prompt))
        if not math.isfinite(number) or number <= 0:
            print("Please enter a number greater than zero.")
            return None
        return number
    except ValueError:
        print("Please enter a valid amount.")
        return None


class MarketplaceBase(ABC):
    """Abstract base class: the contract that every marketplace must follow.

    It cannot be instantiated directly. A subclass must provide every method
    marked @abstractmethod, otherwise Python raises a TypeError when the
    subclass is created. The base class itself supplies start_up(), which
    fixes the order of the start-up steps (the template method pattern).
    """

    def start_up(self):
        """Run the start-up steps in the order the program needs.

        The order matters: products need the sellers to be loaded first, and
        carts need both the users and the products.
        """
        self.create_files()
        self.load_users()
        self.create_default_users()
        self.load_categories()
        self.load_products()
        self.create_default_categories()
        self.create_default_products()
        self.load_carts()

    # ---------- start-up steps: each subclass decides how data is stored ----------

    @abstractmethod
    def create_files(self):
        """Prepare the storage that the marketplace needs."""

    @abstractmethod
    def load_users(self):
        """Load the saved users."""

    @abstractmethod
    def create_default_users(self):
        """Create the starter accounts when there are no users."""

    @abstractmethod
    def load_categories(self):
        """Load the saved categories."""

    @abstractmethod
    def load_products(self):
        """Load the saved products."""

    @abstractmethod
    def create_default_categories(self):
        """Create the starter categories when there are none."""

    @abstractmethod
    def create_default_products(self):
        """Create the starter products when there are none."""

    @abstractmethod
    def load_carts(self):
        """Load the saved carts."""

    # ---------- main operations that the menus rely on ----------

    @abstractmethod
    def register(self):
        """Create a new customer or seller account."""

    @abstractmethod
    def login(self):
        """Return the logged-in user, or None if login fails."""

    @abstractmethod
    def purchase(self, customer, cart):
        """Check out the customer's cart."""

    @abstractmethod
    def cancel_order(self, customer):
        """Cancel one of the customer's orders."""

    @abstractmethod
    def sales_report(self, seller_filter=None):
        """Show the sales report, optionally for one seller."""

class Marketplace(MarketplaceBase):
    """Main service that manages users, products, carts, reviews and complaints."""
    def __init__(self):
        """Load all saved data from the CSV files and create the order and report services."""
        self.users = []
        self.products = []
        self.categories = set()
        self.carts = {}       #username -> Cart

        # The order of these steps is defined once in MarketplaceBase.start_up().
        self.start_up()

        # Connect the separate order and report services.
        self.order_service = OrderService(self)
        self.report_service = ReportService(self)

    
    def create_files(self):
        """Create CSV files with headers inside the data directory."""

        os.makedirs("data", exist_ok=True)

        file_headers = {
            "users.csv": [
                "user_id", "username", "password", "role", "status", "must_change_password"
            ],
            "products.csv": [
                "product_id", "name", "category", "price",
                "stock", "seller_username", "description"
            ],
            "categories.csv": ["category"],
            "carts.csv": ["username", "product_id", "quantity"],
            "orders.csv": [
                "order_id", "customer_username", "product_id",
                "product_name", "category", "seller_name",
                "quantity", "price", "subtotal", "status"
            ],
            "payments.csv": [
                "order_id", "customer_username", "method",
                "amount", "status"
            ],
            "reviews.csv": [
                "product_id", "username", "rating", "comment"
            ],
            "complaints.csv": [
                "complaint_id", "username", "subject",
                "message", "status"
            ],
            "password_requests.csv": [
                "request_id", "username", "status"
            ]
        }

        for filename, headers in file_headers.items():
            file_path = get_data_path(filename)

            if not os.path.exists(file_path):
                with open(
                    file_path, "w", newline="", encoding="utf-8"
                ) as file:
                    writer = csv.writer(file)
                    writer.writerow(headers)

    def load_users(self):
        """Load user records and rebuild the correct user subclass."""
        self._users_need_rehash_save = False

        with open(get_data_path("users.csv"), "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                try:
                    user_id = row["user_id"]
                    username = row["username"]
                    password = row["password"]
                    role = row["role"]
                    status = row["status"]
                    must_change = row.get("must_change_password", "False") == "True"

                    if role == "customer":
                        user = Customer(user_id, username, password, status, must_change)
                    elif role == "seller":
                        user = Seller(user_id, username, password, status, must_change)
                    elif role == "admin":
                        user = Admin(user_id, username, password, status, must_change)
                    else:
                        continue

                    migrated_value, did_migrate = migrate_if_plaintext(password)
                    if did_migrate:
                        user.password = migrated_value
                        self._users_need_rehash_save = True

                    self.users.append(user)

                except (KeyError, TypeError, ValueError):
                    print("Invalid user record skipped.")

        if self._users_need_rehash_save:
            self.save_users()


    def save_users(self):
        """Save all user objects as CSV records."""
        with open(get_data_path("users.csv"), "w", newline="", encoding="utf-8") as file:
            headers = [
                "user_id", "username", "password", "role", "status",
                "must_change_password"
            ]
            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()

            for user in self.users:
                if isinstance(user, Admin):
                    role = "admin"
                elif isinstance(user, Seller):
                    role = "seller"
                else:
                    role = "customer"

                writer.writerow({
                    "user_id": user.user_id,
                    "username": user.username,
                    "password": user.password,
                    "role": role,
                    "status": user.status,
                    "must_change_password": str(user.must_change_password)
                })


    def create_default_users(self):
        """ Seed sample accounts only on a fresh installation; existing accounts are left untouched."""
        if self.users:
            return
        admin = Admin("U001", "AdminA", hash_password("admin123"))
        seller = Seller("U002", "SellerA", hash_password("seller123"), "approved")
        customer = Customer("U003", "CustomerA", hash_password("customer123"))
        self.users.extend([admin, seller, customer])
        self.save_users()
        print("\nDefault demonstration accounts created.")

    def generate_user_id(self):
        """ Find the largest numeric ID suffix and use the next number to avoid duplicate IDs."""
        highest = 0
        for user in self.users:
            try:
                highest = max(highest, int(user.user_id[1:]))
            except ValueError:
                pass
        return "U" + str(highest + 1).zfill(3)

    def register(self):
        """ Validate the new account details, assign a role, then persist the new user."""          
        print("")
        print("*=============== REGISTRATION ==================*")
        print("|                                               |")
        print("|  1. Customer account                          |")
        print("|  2. Seller account (requires admin approval)  |")
        print("|                                               |")
        print("*===============================================*")
        print("")

        choice = input("        Choose account type: ").strip()
        print("")
        if choice not in ("1", "2"):
            print("Invalid account type.")
            return
        username = clean_field(input("Choose username: "))
        password = clean_field(input("Choose password: "))
        if not username:
            print("Username cannot be empty.")
            return
        try:
            validate_password_strength(password)
        except ValueError as error:
            print("Password error:", error)
            return
            
        if any(
            user.username.lower() == username.lower()
            for user in self.users
        ):
            print("Username already exists.")
            return

        user_id = self.generate_user_id()
        if choice == "1":
            user = Customer(user_id, username, hash_password(password))
            role = "customer"
        else:
            user = Seller(user_id, username, hash_password(password), "pending")
            role = "seller"
        self.users.append(user)
        self.save_users()
        print("Registration successful.")
        if role == "seller":
            print("Your seller account is pending admin approval.")

    def create_admin(self):
        """ Only an existing administrator can reach this menu to add another admin account."""
        print("\n========== CREATE NEW ADMIN ==========")
        username = clean_field(input("Admin username: "))
        password = clean_field(input("Admin password: "))
        if not username:
            print("Admin username cannot be empty.")
            return
        try:
            validate_password_strength(password)
        except ValueError as error:
            print("Password error:", error)
            return

        if any(user.username == username for user in self.users):
            print("Username already exists.")
            return
        admin = Admin(self.generate_user_id(), username, hash_password(password))
        self.users.append(admin)
        self.save_users()
        print("New admin created successfully. Admin ID:", admin.user_id)

    def change_own_password(self, user):
        """Logged-in user changes their own password after proving the old one."""
        print("\n========== CHANGE PASSWORD ==========")
        old = input("Current password: ").strip()
        if not verify_password(old, user.password):
            print("Current password is incorrect.")
            return

        new = input("New password: ").strip()
        confirm = input("Confirm new password: ").strip()
        try:
            validate_password_strength(new)
        except ValueError as error:
            print("Password error:", error)
            return
        if new != confirm:
            print("Passwords do not match.")
            return
        if new == old:
            print("New password must differ from the current one.")
            return

        user.password = hash_password(new)
        user.must_change_password = False
        self.save_users()
        print("Password updated successfully.")

    def submit_password_reset_request(self):
        """Anyone at the login screen can ask an admin to reset their password."""
        print("\n========== REQUEST PASSWORD RESET ==========")
        username = input("Your username: ").strip()
        if not username:
            print("Username cannot be empty.")
            return

        generic_message = (
            "If an account with that username exists, an administrator "
            "will review the request. Please contact an admin to follow up."
        )

        target = next(
            (u for u in self.users if u.username.lower() == username.lower()),
            None,
        )

        if target is None or isinstance(target, Admin):
            print(generic_message)
            return

        for row in self.read_password_requests():
            if row["username"].lower() == target.username.lower() \
                    and row["status"] == "Pending":
                print(generic_message)
                return

        request_id = "R" + str(self.count_password_requests() + 1).zfill(3)
        with open(get_data_path("password_requests.csv"), "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([request_id, target.username, "Pending"])

        print(generic_message)

    def read_password_requests(self):
        """Return all password reset request rows as dicts."""
        with open(get_data_path("password_requests.csv"), "r", newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    def count_password_requests(self):
        """Count saved password reset requests."""
        return len(self.read_password_requests())

    def manage_password_requests(self, admin):
        """Admin views pending reset requests and assigns a temporary password."""
        if not isinstance(admin, Admin):
            print("Only administrators can manage password requests.")
            return

        rows = self.read_password_requests()
        pending = [r for r in rows if r["status"] == "Pending"]

        print("\n========== PASSWORD RESET REQUESTS ==========")
        if not pending:
            print("No pending requests.")
            return

        for row in pending:
            print(row["request_id"], "|", row["username"], "|", row["status"])

        request_id = input("\nRequest ID to resolve (Enter to return): ").strip()
        if not request_id:
            return

        selected = next((r for r in pending if r["request_id"] == request_id), None)
        if selected is None:
            print("Pending request not found.")
            return

        target = next(
            (u for u in self.users if u.username.lower() == selected["username"].lower()),
            None,
        )
        if target is None:
            print("The user account no longer exists. Marking request rejected.")
            selected["status"] = "Rejected"
            self.save_password_requests(rows)
            return

        print("\nIMPORTANT: You are about to reset the password for:", target.username)
        print("Verify the requester's identity through an out-of-band channel")
        print("(in person, known phone number, etc.) before assigning a temporary password.")
        confirm = input("Have you verified the requester's identity? (y/n): ").strip().lower()
        if confirm != "y":
            print("Request left as Pending. No password was changed.")
            return

        temp_password = input("Temporary password to assign (min 6 chars): ").strip()
        try:
            validate_password_strength(temp_password)
        except ValueError as error:
            print("Password error:", error)
            return

        target.password = hash_password(temp_password)
        target.must_change_password = True
        self.save_users()

        selected["status"] = "Resolved"
        self.save_password_requests(rows)

        print(f"Temporary password set for {target.username}.")
        print("The user must change this password on next login.")

    def save_password_requests(self, rows):
        """Rewrite the password requests CSV safely."""
        headers = ["request_id", "username", "status"]
        data = [[r["request_id"], r["username"], r["status"]] for r in rows]
        write_csv_safely("password_requests.csv", headers, data)

    def login(self):
        """Allow up to MAX_LOGIN_ATTEMPTS tries, then return to the main menu."""
        print("\n+=========| LOGIN |=========+")
        for attempt in range(1, MAX_LOGIN_ATTEMPTS + 1):
            username = input("| Username: ").strip()
            password = input("| Password: ").strip()
            for user in self.users:
                if user.username == username and verify_password(password, user.password):
                    # A suspended account must not be able to enter any dashboard.
                    if user.status == "suspended":
                        print("This account has been suspended. Please contact an admin.")
                        return None
                    if isinstance(user, Seller) and user.status != "approved":
                        print("Seller account is", user.status + ". Please wait for admin approval.")
                        return None
                    if getattr(user, "must_change_password", False):
                        print("You must change your temporary password before continuing.")
                        self.change_own_password(user)
                        if getattr(user, "must_change_password", False):
                            print("Password change was not completed. Logging out.")
                            return None
                    print("Login successful!")
                    return user

            remaining = MAX_LOGIN_ATTEMPTS - attempt
            if remaining > 0:
                print(f"Incorrect username or password. {remaining} attempt(s) left.\n")

        print("Too many failed attempts. Returning to the main menu.")
        return None
    
    def load_categories(self):
        """Load category names from CSV."""

        with open(get_data_path("categories.csv"), "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                category = row.get("category", "").strip()

                if category:
                    self.categories.add(category)


    def save_categories(self):
        """Save categories in alphabetical order."""

        with open(get_data_path("categories.csv"), "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["category"])

            for category in sorted(self.categories):
                writer.writerow([category])

    def create_default_categories(self):
        """ Add starter categories only when the saved category list is empty."""
        if not self.categories:
            self.categories.update({"Electronics", "Stationery", "Home", "Fashion"})
            self.save_categories()

    def manage_categories(self):
        """Keep category changes synchronized with the TXT file and prevent deleting categories in use."""
        while True:
            print("\n========== CATEGORY MANAGEMENT ==========")
            print("1. View categories")
            print("2. Add category")
            print("3. Delete category")
            print("0. Back")
            choice = input("Choose: ").strip()
            if choice == "1":
                if self.categories:
                    for category in sorted(self.categories):
                        print("-", category)
                else:
                    print("No categories.")
            elif choice == "2":
                category = clean_field(input("New category name: "))
                if category:
                    self.categories.add(category)
                    self.save_categories()
                    print("Category saved.")
                else:
                    print("Category cannot be empty.")
            elif choice == "3":
                category = input("Category to delete: ").strip()
                if any(p.category == category for p in self.products):
                    print("Cannot delete a category currently used by a product.")
                elif category in self.categories:
                    self.categories.remove(category)
                    self.save_categories()
                    print("Category deleted.")
                else:
                    print("Category not found.")
            elif choice == "0":
                break
            else:
                print("Invalid choice.")


    def load_products(self):
        """Load products and reconnect each product to its seller object."""

        seller_dictionary = {
            user.username: user
            for user in self.users
            if isinstance(user, Seller)
        }

        with open(get_data_path("products.csv"), "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                try:
                    seller = seller_dictionary.get(row["seller_username"])

                    if seller is None:
                        continue

                    price = float(row["price"])
                    stock = int(row["stock"])

                    if not math.isfinite(price) or price <= 0 or stock < 0:
                        continue

                    product = Product(
                        row["product_id"],
                        row["name"],
                        row["category"],
                        price,
                        stock,
                        seller,
                        row["description"]
                    )

                    self.products.append(product)
                    self.categories.add(product.category)

                except (KeyError, ValueError, TypeError):
                    print("Invalid product record skipped.")


    def save_products(self):
        """Save products safely using a temporary CSV file."""

        headers = [
            "product_id", "name", "category", "price",
            "stock", "seller_username", "description"
        ]

        rows = []

        for product in self.products:
            rows.append([
                product.product_id,
                product.name,
                product.category,
                product.price,
                product.get_stock(),
                product.seller.username,
                product.description
            ])

        write_csv_safely("products.csv", headers, rows)

    def create_default_products(self):
        """Add sample products only when no products have been loaded."""
        if self.products:
            return
        seller = next((u for u in self.users if isinstance(u, Seller)), None)
        if seller is None:
            return
        self.products.extend([
            Product("P001", "Keyboard", "Electronics", 2500, 10, seller,
                    "Mechanical keyboard with responsive keys."),
            Product("P002", "Mouse", "Electronics", 1200, 15, seller,
                    "Comfortable computer mouse for everyday use."),
            Product("P003", "Notebook", "Stationery", 200, 30, seller,
                    "Ruled notebook for notes and study.")
        ])
        self.save_products()

    def generate_product_id(self):
        """ Use the next numeric suffix and pad it to three digits (for example, P004)."""
        highest = 0
        for product in self.products:
            try:
                highest = max(highest, int(product.product_id[1:]))
            except ValueError:
                pass
        return "P" + str(highest + 1).zfill(3)

    def add_product(self, seller):
        """ Collect and validate details before creating and saving the new Product object."""
        print("\n========== ADD PRODUCT ==========")
        name = clean_field(input("Product name: "))
        if not name:
            print("Product name cannot be empty.")
            return
        print("Categories:", ", ".join(sorted(self.categories)))
        category = clean_field(input("Category (or type a new one): "))
        if not category:
            print("Category cannot be empty.")
            return
        description = clean_field(input("Product description: "))
        price = get_positive_float("Price (Rs.): ")
        stock = get_positive_integer("Opening stock: ", allow_zero=True)
        if price is None or stock is None:
            return
        if category not in self.categories:
            self.categories.add(category)
            self.save_categories()
        product = Product(
            self.generate_product_id(), name, category, price, stock,
            seller, description
        )
        self.products.append(product)
        self.save_products()
        print("Product added successfully. Product ID:", product.product_id)

    def find_product(self, product_id):
        """Find and return a product by ID, or return None if it does not exist."""
        for product in self.products:
            if product.product_id == product_id:
                return product
        return None

    def edit_product(self, seller):
        """Allow a seller to view and update only products belonging to that seller."""
        self.display_seller_products(seller)
        product = self.find_product(input("Product ID to view/edit: ").strip())
        if product is None or product.seller.username != seller.username:
            print("Your product was not found.")
            return

        while True:
            print("\n========== VIEW / EDIT YOUR PRODUCT ==========")
            self.display_products([product])
            print("1. Edit product details")
            print("0. Back")
            choice = input("Choose: ").strip()

            if choice == "1":
                print("Press Enter to keep the current value.")
                name = input("Name [" + product.name + "]: ").strip()
                category = input("Category [" + product.category + "]: ").strip()
                description = input("Description [" + product.description + "]: ").strip()
                price_text = input("Price [" + str(product.price) + "]: ").strip()
                if name:
                    product.name = clean_field(name)
                if category:
                    product.category = clean_field(category)
                    self.categories.add(product.category)
                    self.save_categories()
                if description:
                    product.description = clean_field(description)
                if price_text:
                    try:
                        new_price = float(price_text)
                        if not math.isfinite(new_price) or new_price <= 0:
                            raise ValueError
                        product.price = new_price
                    except ValueError:
                        print("Invalid price. Price was not changed.")
                self.save_products()
                print("Product details updated.")

            elif choice == "0":
                break
            else:
                print("Invalid choice.")

    def delete_product(self, seller):
        """Delete a seller product after checking ownership and confirmation."""
        self.display_seller_products(seller)
        product = self.find_product(input("Product ID to delete: ").strip())
        if product is None or product.seller.username != seller.username:
            print("Your product was not found.")
            return
        confirm = input("Delete " + product.name + "? (y/n): ").lower()
        if confirm == "y":
            self.products.remove(product)
            self.save_products()
            self.remove_product_from_carts(product.product_id)
            print("Product deleted.")

    def restock_product(self, seller):
        """Increase stock for a product owned by the logged-in seller."""
        self.display_seller_products(seller)
        product = self.find_product(input("Product ID to restock: ").strip())
        if product is None or product.seller.username != seller.username:
            print("Your product was not found.")
            return
        quantity = get_positive_integer("Additional stock: ")
        if quantity is not None:
            product.restock(quantity)
            self.save_products()
            print("Stock updated.")  

    def display_products(self, product_list=None):
        """Display product names centered in boxes alongside product details."""
        print("\n========== AVAILABLE PRODUCTS ==========")
        products = self.products if product_list is None else product_list
        if not products:
            print("No products available.")
            return
        for number, product in enumerate(products, start=1):
            words = product.name.split()
            name_lines = []
            current_line = ""
            for word in words:
                while len(word) > 20:
                    if current_line:
                        name_lines.append(current_line)
                        current_line = ""
                    name_lines.append(word[:20])
                    word = word[20:]
                if not word:
                    continue
                candidate = current_line + (" " if current_line else "") + word
                if len(candidate) <= 20:
                    current_line = candidate
                else:
                    if current_line:
                        name_lines.append(current_line)
                    current_line = word
            if current_line:
                name_lines.append(current_line)
            name_lines = name_lines[:5]
            top_padding = (5 - len(name_lines)) // 2
            name_lines = ([""] * top_padding + name_lines)
            name_lines += [""] * (5 - len(name_lines))
            right = [
                product.name,
                "-" * min(len(product.name), 30),
                product.description,
                "Category: " + product.category,
                "Product ID: " + product.product_id,
                "Price: Rs. " + format(product.price, ".2f"),
                "Stock: " + str(product.get_stock()),
                "Seller: " + product.seller.username
            ]
            description_words = product.description.split()
            wrapped = []
            current = ""
            for word in description_words:
                if len(current) + len(word) + (1 if current else 0) > 34:
                    wrapped.append(current)
                    current = word
                else:
                    current = current + (" " if current else "") + word
            if current:
                wrapped.append(current)
            right[2:3] = wrapped if wrapped else [""]

            print("\n" + "=" * 78)
            total_rows = max(7, len(right))
            for row in range(total_rows):
                if row == 0:
                    left = "+--------------------+"
                elif row == 6:
                    left = "+--------------------+"
                elif 1 <= row <= 5:
                    left = "|" + name_lines[row - 1].center(20)[:20] + "|"
                else:
                    left = " " * 22
                detail = right[row] if row < len(right) else ""
                prefix = f"{number}) " if row == 0 else "   "
                print(prefix + left + "    " + detail)
        print("\n" + "=" * 78)

    def display_seller_products(self, seller):
        """Display only the products associated with the selected seller."""
        print("\n========== YOUR PRODUCTS ==========")
        found = [p for p in self.products if p.seller.username == seller.username]
        if not found:
            print("You have not added any products.")
            return
        for product in found:
            product.display()

    def search_products(self):
        """Search product names and categories using a case-insensitive keyword."""
        keyword = input("Search by product name or category: ").strip().lower()
        results = [
            p for p in self.products
            if keyword in p.name.lower() or keyword in p.category.lower()
        ]
        self.display_products(results)

    
    def load_carts(self):
        """Restore valid saved cart items."""

        with open(get_data_path("carts.csv"), "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                try:
                    username = row["username"]
                    product_id = row["product_id"]
                    quantity = int(row["quantity"])

                    customer = next(
                        (
                            user for user in self.users
                            if isinstance(user, Customer)
                            and user.username == username
                        ),
                        None
                    )

                    product = self.find_product(product_id)

                    if customer and product and 0 < quantity <= product.get_stock():
                        cart = self.carts.setdefault(
                            username, Cart(customer)
                        )
                        cart.items.append(CartItem(product, quantity))

                except (KeyError, ValueError, TypeError):
                    print("Invalid cart record skipped.")

    def save_carts(self):
        """Save every customer's cart."""

        with open(get_data_path("carts.csv"), "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["username", "product_id", "quantity"])

            for username, cart in self.carts.items():
                for item in cart.items:
                    writer.writerow([
                        username,
                        item.product.product_id,
                        item.quantity
                    ])


    def get_cart(self, customer):
        """Return the customer cart, creating one if this customer has none yet."""
        if customer.username not in self.carts:
            self.carts[customer.username] = Cart(customer)
        return self.carts[customer.username]


    def save_order(self, order):
        """Append each order item as a separate CSV record."""

        headers = [
            "order_id", "customer_username", "product_id",
            "product_name", "category", "seller_name",
            "quantity", "price", "subtotal", "status"
        ]

        with open(get_data_path("orders.csv"), "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)

            for item in order.items:
                writer.writerow([
                    order.order_id,
                    order.customer.username,
                    item.product_id,
                    item.product_name,
                    item.category,
                    item.seller_name,
                    item.quantity,
                    item.price,
                    item.subtotal(),
                    order.status
                ])



    def read_order_records(self):
        """Return order records as lists in the existing field order."""

        with open(get_data_path("orders.csv"), "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            records = []

            for row in reader:
                try:
                    records.append([
                        row["order_id"],
                        row["customer_username"],
                        row["product_id"],
                        row["product_name"],
                        row["category"],
                        row["seller_name"],
                        row["quantity"],
                        row["price"],
                        row["subtotal"],
                        row["status"]
                    ])
                except KeyError:
                    continue

        return records


    def view_customer_orders(self, customer):
        """Display order history belonging to the selected customer only."""
        print("\n========== YOUR ORDER HISTORY ==========")
        found = False
        grouped = {}
        for data in self.read_order_records():
            if data[1] == customer.username:
                grouped.setdefault(data[0], []).append(data)
        for order_id, rows in grouped.items():
            found = True
            print("\nOrder:", order_id, "| Status:", rows[0][9])
            for row in rows:
                print(row[3], "x", row[6], "| Rs.", row[8])
        if not found:
            print("You have no previous orders.")

    def remove_product_from_carts(self, product_id):
        """Remove a deleted product from every customer's cart and save the carts."""
        for cart in self.carts.values():
            cart.items = [i for i in cart.items if i.product.product_id != product_id]
        self.save_carts()

    def remove_unavailable_items(self, cart):
        """Safety net: drop any cart line whose product no longer exists."""
        removed = False
        for item in cart.items[:]:
            if item.product not in self.products:
                print("Removed from cart (no longer available):", item.product.name)
                cart.items.remove(item)
                removed = True
        if removed:
            self.save_carts()

    def save_payment(self, order, method):
        """Append a payment record to the CSV file."""

        with open(get_data_path("payments.csv"), "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)

            writer.writerow([
                order.order_id,
                order.customer.username,
                method,
                order.calculate_total(),
                "Successful"
            ])


    def count_order_lines(self):
        """Count saved order-item records for generating the next order ID."""
        return len(self.read_order_records())

    def write_review(self, customer):
        """Allow customers to review products they have purchased."""

        self.display_products()

        product_id = input("Product ID to review: ").strip()
        product = self.find_product(product_id)

        if product is None:
            print("Product not found.")
            return

        # Check whether this customer purchased this product.
        purchased = False

        for row in self.read_order_records():
            if (
                row[1] == customer.username
                and row[2] == product_id
                and row[9] != "Cancelled"
            ):
                purchased = True
                break

        if not purchased:
            print("You must purchase this product before reviewing it.")
            return

        # Check whether the customer already reviewed this product.
        with open(get_data_path("reviews.csv"), "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                if (
                    row["product_id"] == product_id
                    and row["username"].lower() == customer.username.lower()
                ):
                    print("You have already reviewed this product.")
                    return

        rating = get_positive_integer("Rating (1-5): ")

        if rating is None or rating > 5:
            print("Rating must be between 1 and 5.")
            return

        comment = input("Write your review: ").strip()

        if not comment:
            print("Review cannot be empty.")
            return

        with open(get_data_path("reviews.csv"), "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow([
                product.product_id,
                customer.username,
                rating,
                comment
            ])

        print("Review saved successfully.")


    def view_reviews(self):
        """Show all reviews and the average rating for a chosen product."""
        self.display_products()
        product = self.find_product(input("Product ID to view reviews: ").strip())
        if product is None:
            print("Product not found.")
            return
        reviews = []

        with open(get_data_path("reviews.csv"), "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                if row["product_id"] == product.product_id:
                    try:
                        reviews.append((
                            row["username"],
                            int(row["rating"]),
                            row["comment"]
                        ))
                    except (ValueError, KeyError):
                        continue
        print("\n========== REVIEWS FOR", product.name.upper(), "==========")
        if not reviews:
            print("No reviews yet for this product.")
            return
        average = sum(r[1] for r in reviews) / len(reviews)
        print(f"Average rating: {average:.1f}/5 ({len(reviews)} review(s))\n")
        for username, rating, comment in reviews:
            print(f"{username} | Rating: {rating}/5")
            print("   ", comment)

    def submit_complaint(self, customer):
        """Collect a complaint and save it with a reference ID and Open status."""
        subject = clean_field(input("Complaint subject: "))
        message = clean_field(input("Describe your complaint: "))
        if not subject or not message:
            print("Both fields are required.")
            return
        complaint_id = "C" + str(self.count_complaints() + 1).zfill(3)
        with open(get_data_path("complaints.csv"), "a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)

            writer.writerow([
                complaint_id,
                customer.username,
                subject,
                message,
                "Open"
            ])
        print("Complaint submitted. Reference:", complaint_id)

    def count_complaints(self):
        """Count saved complaint records."""

        with open(get_data_path("complaints.csv"), "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            return sum(1 for _ in reader)

# ============================================================
# 1. ADMIN FUNCTIONS
# ============================================================

    def display_users(self):
        """Display all registered accounts with their roles and statuses."""
        print("\n========== REGISTERED USERS ==========")
        for user in self.users:
            if isinstance(user, Admin):
                role = "Admin"
            elif isinstance(user, Seller):
                role = "Seller"
            else:
                role = "Customer"
            print(user.user_id, "|", user.username, "|", role,
                  "| Status:", user.status)

    def manage_users(self):
        """Allow an administrator to suspend or reactivate non-admin accounts."""
        while True:
            print("\n========== USER MANAGEMENT ==========")
            self.display_users()
            print("\n1. Suspend a user")
            print("2. Reactivate a user")
            print("0. Back")
            choice = input("Choose: ").strip()
            if choice == "0":
                break
            if choice not in ("1", "2"):
                print("Invalid choice.")
                continue
            user_id = input("User ID: ").strip()
            selected = next((u for u in self.users if u.user_id == user_id), None)
            if selected is None:
                print("User not found.")
                continue
            if isinstance(selected, Admin):
                print("Admin accounts cannot be suspended from this menu.")
                continue
            if choice == "1":
                selected.status = "suspended"
                print("User suspended.")
            else:
                selected.status = "approved"
                print("User reactivated.")
            self.save_users()

    def manage_sellers(self):
        """Allow an administrator to approve or reject seller registrations."""

        print("\n========== SELLER APPROVAL ==========")
        sellers = [u for u in self.users if isinstance(u, Seller)]
        if not sellers:
            print("No seller accounts.")
            return
        for seller in sellers:
            print(seller.user_id, "|", seller.username, "|", seller.status)
        user_id = input("Seller ID to update (Enter to return): ").strip()
        if not user_id:
            return
        seller = next((u for u in sellers if u.user_id == user_id), None)
        if seller is None:
            print("Seller not found.")
            return
        print("1. Approve")
        print("2. Reject")
        choice = input("Choose: ").strip()
        if choice == "1":
            seller.status = "approved"
        elif choice == "2":
            seller.status = "rejected"
        else:
            print("Invalid choice.")
            return
        self.save_users()
        print("Seller status updated:", seller.status)

    def admin_manage_products(self):
        """Allow an administrator to view, edit, and delete any product."""
        while True:
            print("\n========== ADMIN PRODUCT MANAGEMENT ==========")
            print("1. View all products")
            print("2. View/Edit product")
            print("3. Delete product")
            print("0. Back")
            choice = input("Choose: ").strip()

            if choice == "1":
                self.display_products()

            elif choice == "2":
                self.display_products()
                product = self.find_product(input("\nProduct ID to view/edit: ").strip())
                if product is None:
                    print("Product not found.")
                    continue

                while True:
                    print("\n========== VIEW / EDIT PRODUCT ==========")
                    self.display_products([product])
                    print("1. Edit product details")
                    print("0. Back")
                    action = input("Choose: ").strip()

                    if action == "1":
                        print("Press Enter to keep the current value.")
                        name = input("New name [" + product.name + "]: ").strip()
                        category = input("New category [" + product.category + "]: ").strip()
                        description = input("New description [" + product.description + "]: ").strip()
                        price = input("New price [" + str(product.price) + "]: ").strip()
                        if name:
                            product.name = clean_field(name)
                        if category:
                            product.category = clean_field(category)
                            self.categories.add(product.category)
                            self.save_categories()
                        if description:
                            product.description = clean_field(description)
                        if price:
                            try:
                                value = float(price)
                                if math.isfinite(value) and value > 0:
                                    product.price = value
                                else:
                                        print("Price must be a valid positive number.")
                            except ValueError:
                                print("Invalid price; unchanged.")
                        self.save_products()
                        print("Product details updated.")

                    elif action == "0":
                        break
                    else:
                        print("Invalid choice.")

            elif choice == "3":
                self.display_products()
                product = self.find_product(input("Product ID to delete: ").strip())
                if product is None:
                    print("Product not found.")
                    continue
                if input("Confirm deletion? (y/n): ").lower() == "y":
                    self.products.remove(product)
                    self.remove_product_from_carts(product.product_id)
                    self.save_products()
                    print("Product deleted.")

            elif choice == "0":
                break
            else:
                print("Invalid choice.")

    def manage_orders(self):
        """Display orders and let an administrator update their status."""
        records = self.read_order_records()
        if not records:
            print("No orders recorded.")
            return
        grouped = {}
        for row in records:
            grouped.setdefault(row[0], []).append(row)
        for order_id, rows in grouped.items():
            print("\n", order_id, "| Customer:", rows[0][1],
                  "| Status:", rows[0][9])
            for row in rows:
                print(row[3], "x", row[6], "| Rs.", row[8])
        order_id = input("\nOrder ID to update (Enter to return): ").strip()
        if not order_id:
            return
        if order_id not in grouped:
            print("Order not found.")
            return
        print("1. Mark as Processing")
        print("2. Mark as Completed")
        print("3. Cancel order")
        choice = input("Choose: ").strip()
        status = {"1": "Processing", "2": "Completed", "3": "Cancelled"}.get(choice)
        if status is None:
            print("Invalid choice.")
            return
        old_status = grouped[order_id][0][9]

        if old_status == "Completed":
            print("A completed order cannot be updated or cancelled.")
            return
        if status == "Cancelled" and old_status != "Cancelled":
            for row in grouped[order_id]:
                product = self.find_product(row[2])
                if product:
                    product.restock(int(row[6]))
            self.save_products()
        elif old_status == "Cancelled" and status != "Cancelled":
            print("A cancelled order cannot be reactivated here.")
            return
        self.rewrite_order_status(order_id, status)
        print("Order status updated.")

    def manage_complaints(self):
        """Display complaints and mark a selected complaint as resolved."""
        with open(get_data_path("complaints.csv"), "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            rows = list(reader)

        if not rows:
            print("No complaints.")
            return

        for row in rows:
            print(
                row["complaint_id"], "|",
                row["username"], "|",
                row["subject"], "|",
                row["message"], "| Status:",
                row["status"]
            )

        complaint_id = input(
            "\nComplaint ID to resolve (Enter to return): "
        ).strip()

        if not complaint_id:
            return

        found = False

        for row in rows:
            if row["complaint_id"] == complaint_id:
                row["status"] = "Resolved"
                found = True

        with open(get_data_path("complaints.csv"), "w", newline="", encoding="utf-8") as file:
            headers = [
                "complaint_id", "username", "subject",
                "message", "status"
            ]

            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

        print("Complaint marked as resolved." if found else "Complaint not found.")

    # ==================================================
    # ORDER SERVICE CONNECTIONS
    # ==================================================

    def purchase(self, customer, cart):
        """Delegate checkout to OrderService."""
        return self.order_service.purchase(customer, cart)

    def cancel_order(self, customer):
        """Delegate order cancellation to OrderService."""
        return self.order_service.cancel_order(customer)

    def rewrite_order_status(self, order_id, status):
        """Delegate order status updates to OrderService."""
        return self.order_service.rewrite_order_status(order_id, status)

    # ==================================================
    # REPORT SERVICE CONNECTION
    # ==================================================

    def sales_report(self, seller_filter=None):
        """Delegate sales reporting to ReportService."""
        return self.report_service.sales_report(seller_filter)

    def seller_orders(self, seller):
        """Display order items that belong to the selected seller."""
        found = False
        for row in self.read_order_records():
            if row[5] == seller.username:
                found = True
                print(row[0], "| Customer:", row[1], "| Product:", row[3],
                    "| Quantity:", row[6], "| Status:", row[9])
        if not found:
            print("No orders for your products.")

