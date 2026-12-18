import csv
import math
import os

"""created tuples to store valid values."""
USER_ROLES = ("customer", "seller", "admin")
MAX_LOGIN_ATTEMPTS = 3

def clean_field(value):
    """Keep TXT fields safe by replacing characters that could split a record."""
    return str(value).replace("|", "/").replace("\n", " ").strip()


def pause():
    """Gives the user some time to read the result before the next menu is displayed."""
    input("\nPress Enter to continue...")


def get_positive_integer(prompt, allow_zero=False):
    """ Convert the typed value to an integer and reject values outside the allowed range."""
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
    """ Convert the typed value to a decimal and reject zero, negative, or non-numeric input."""
    try:
        number = float(input(prompt))
        if number <= 0:
            print("Please enter a number greater than zero.")
            return None
        return number
    except ValueError:
        print("Please enter a valid amount.")
        return None


def write_csv_safely(filename, headers, rows):
    """Write a complete CSV file through a temporary file."""

    temporary_file = filename + ".tmp"

    try:
        with open(
            temporary_file,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)
            writer.writerow(headers)
            writer.writerows(rows)

        # Replace the original only after the temporary file is complete.
        os.replace(temporary_file, filename)

    except Exception:
        if os.path.exists(temporary_file):
            os.remove(temporary_file)

        raise


class User:
    def __init__(self, user_id, username, password, status="approved"): 
        """Created constructor for User class to store account details shared by all users"""

        self.user_id = user_id
        self.username = username
        self.password = password
        self.status = status

    def dashboard(self):
        """ Each subclass overrides this method so the same call displays a role-specific menu."""
        print("General user dashboard")

class Seller(User):
    def dashboard(self):
        """ Also used Inheritance and runtime polymorphism by overriding the dashboard() method so each user role displays its own dashboard."""
        print("\n========== SELLER DASHBOARD ==========")
        print("Welcome,", self.username)
        if self.status != "approved":
            print("Account status:", self.status.upper())
            print("Your seller account must be approved by an admin.")
            print("0. Logout")
            return
        print("1. View my products")
        print("2. Add product")
        print("3. View/Edit product")
        print("4. Delete product")
        print("5. Restock product")
        print("6. View my orders")
        print("7. View sales report")
        print("0. Logout")

class Customer(User):
    def dashboard(self):
        """ Using Inheritance and run time polymorphism same as seller class."""
        print("\n========== CUSTOMER DASHBOARD ==========")
        print("Welcome,", self.username)
        print("1. Browse products")
        print("2. Search products")
        print("3. View shopping cart")
        print("4. View my orders")
        print("5. Cancel an order")
        print("6. Write a product review")
        print("7. Submit a complaint")
        print("8. View product reviews")
        print("0. Logout")

class Admin(User):
    def dashboard(self):
        """Display the menu for this user role."""
        print("\n========== ADMIN DASHBOARD ==========")
        print("Welcome,", self.username)
        print("1. View all users")
        print("2. Approve/reject seller accounts")
        print("3. View, edit or delete products")
        print("4. Manage categories")
        print("5. View/manage orders")
        print("6. View complaints")
        print("7. View sales report")
        print("8. Create new admin")
        print("0. Logout")


class Product:
    def __init__(self, product_id, name, category, price, stock,
                 seller, description="No description provided."):
        """ Storing the account details shared by all user roles."""
        self.product_id = product_id
        self.name = name
        self.category = category
        self.price = price
        self.description = description
        self.seller = seller                 #Used Association
        self.__stock = stock                 #Used Encapsulation

    def get_stock(self):
        """ ing stock through a method instead of allowing other classes to edit the attribute."""
        return self.__stock

    def reduce_stock(self, quantity):
        """ Checks the requested quantity before changing the private stock value."""
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
        if quantity > self.__stock:
            raise ValueError("Insufficient stock.")
        self.__stock -= quantity

    def restock(self, quantity):
        """ Increases the private stock only when a positive quantity is supplied."""
        if quantity <= 0:
            raise ValueError("Restock quantity must be greater than zero.")
        self.__stock += quantity

    def set_stock(self, quantity):
        """ Keeps stock valid by preventing it from becoming negative."""
        if quantity < 0:
            raise ValueError("Stock cannot be negative.")
        self.__stock = quantity

    def display(self):
        """ Show the saved product/order details in a consistent readable layout."""
        print(
            f"{self.product_id} | {self.name} | {self.category} | "
            f"Rs.{self.price:.2f} | Stock: {self.__stock} | "
            f"Seller: {self.seller.username}"
        )

class Cart:
    def __init__(self, customer):
        """ Store the account details shared by all user roles."""
        self.customer = customer
        self.items = []

    def add_item(self, product, quantity):
        """ Merge duplicate products into one cart line and make sure the requested quantity is available."""
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
        if quantity > product.get_stock():
            raise ValueError("Not enough stock.")
        for item in self.items:
            if item.product.product_id == product.product_id:
                if item.quantity + quantity > product.get_stock():
                    raise ValueError("Not enough stock for that total quantity.")
                item.quantity += quantity
                return
        self.items.append(CartItem(product, quantity))

    def remove_item(self, product_id):
        """ Find the matching cart line by product ID and remove only that item."""
        for item in self.items:
            if item.product.product_id == product_id:
                self.items.remove(item)
                return True
        return False

    def calculate_total(self):
        """ Add each cart line subtotal to get the complete cart value."""
        total = 0
        for item in self.items:
            total += item.subtotal()
        return total

    def display(self):
        print("\n========== SHOPPING CART ==========")
        if not self.items:
            print("Your cart is empty.")
            return
        for item in self.items:
            print(
                item.product.product_id, "|", item.product.name,
                "| Quantity:", item.quantity,
                "| Subtotal: Rs.", format(item.subtotal(), ".2f")
            )
        print("Total: Rs.", format(self.calculate_total(), ".2f"))

class CartItem:
    def __init__(self, product, quantity):
        self.product = product
        self.quantity = quantity

    def subtotal(self):
        return self.product.price * self.quantity

class OrderItem:
    def __init__(self, product, quantity):
        """Create the object and initialize its required data."""
        self.product_id = product.product_id
        self.product_name = product.name
        self.category = product.category
        self.seller_name = product.seller.username
        self.quantity = quantity
        self.price = product.price

    def subtotal(self):
        """Calculate and return the value of this item."""
        return self.price * self.quantity


class Order:
    def __init__(self, order_id, customer, cart):
        """ Storing the account details shared by all user roles."""
        self.order_id = order_id
        self.customer = customer
        self.status = "Placed"
        self.items = []
        for cart_item in cart.items:
            self.items.append(OrderItem(cart_item.product, cart_item.quantity))

    def calculate_total(self):
        """ Adds each cart line subtotal to get the complete cart value."""
        total = 0
        for item in self.items:
            total += item.subtotal()
        return total

    def display(self):
        """ Show the saved product/order details in a proper readable layout."""
        print("\nOrder ID:", self.order_id, "| Customer:", self.customer.username)
        print("Status:", self.status)
        for item in self.items:
            print(item.product_name, "x", item.quantity,
                  "= Rs.", format(item.subtotal(), ".2f"))
        print("Order total: Rs.", format(self.calculate_total(), ".2f"))


class CardPayment:
    def pay(self, amount):
        """ Both payment classes expose the same method, allowing either to be used interchangeably."""
        print(f"Card payment recorded: Rs.{amount:.2f}")
        return True


class CashPayment:
    def pay(self, amount):
        print(f"Cash payment recorded: Rs.{amount:.2f}")
        return True


def process_payment(payment_method, amount):
    """Using Duck typing: any object with a pay(amount) method can be used."""
    """This function does not check the payment class; it simply calls its shared pay() method."""
    return payment_method.pay(amount)

class Marketplace:
    def __init__(self):
        """ Store the account details shared by all user roles."""
        self.users = []
        self.products = []
        self.categories = set()
        self.carts = {}       #username -> Cart
        self.create_files()
        self.load_users()
        self.create_default_users()
        self.load_categories()
        self.load_products()
        self.create_default_categories()
        self.create_default_products()
        self.load_carts()

    
    def create_files(self):
        """Create CSV files with headers if they do not already exist."""

        file_headers = {
            "users.csv": [
                "user_id", "username", "password", "role", "status"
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
            ]
        }

        for filename, headers in file_headers.items():
            if not os.path.exists(filename):
                with open(
                    filename, "w", newline="", encoding="utf-8"
                ) as file:
                    writer = csv.writer(file)
                    writer.writerow(headers)



    def load_users(self):
        """Load user records and rebuild the correct user subclass."""

        with open("users.csv", "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                try:
                    user_id = row["user_id"]
                    username = row["username"]
                    password = row["password"]
                    role = row["role"]
                    status = row["status"]

                    if role == "customer":
                        user = Customer(user_id, username, password, status)
                    elif role == "seller":
                        user = Seller(user_id, username, password, status)
                    elif role == "admin":
                        user = Admin(user_id, username, password, status)
                    else:
                        continue

                    self.users.append(user)

                except (KeyError, TypeError):
                    print("Invalid user record skipped.")



    def save_users(self):
        """Save all user objects as CSV records."""

        with open("users.csv", "w", newline="", encoding="utf-8") as file:
            headers = [
                "user_id", "username", "password", "role", "status"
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
                    "status": user.status
                })


    def create_default_users(self):
        """ Seed sample accounts only on a fresh installation; existing accounts are left untouched."""
        if self.users:
            return
        admin = Admin("U001", "AdminA", "admin123")
        seller = Seller("U002", "SellerA", "seller123", "approved")
        customer = Customer("U003", "CustomerA", "customer123")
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
        return "U" + str(highest + 1)

    def register(self):
        """ Validate the new account details, assign a role, then persist the new user."""
        print("\n========== REGISTRATION ==========")
        print("1. Customer account")
        print("2. Seller account (requires admin approval)")
        choice = input("Choose account type: ").strip()
        if choice not in ("1", "2"):
            print("Invalid account type.")
            return
        username = clean_field(input("Choose username: "))
        password = clean_field(input("Choose password: "))
        if not username or not password:
            print("Username and password cannot be empty.")
            return
        if any(
            user.username.lower() == username.lower()
            for user in self.users
        ):
            print("Username Already exists.")

        user_id = self.generate_user_id()
        if choice == "1":
            user = Customer(user_id, username, password)
            role = "customer"
        else:
            user = Seller(user_id, username, password, "pending")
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
        if not username or not password:
            print("Fields cannot be empty.")
            return
        if any(user.username == username for user in self.users):
            print("Username already exists.")
            return
        admin = Admin(self.generate_user_id(), username, password)
        self.users.append(admin)
        self.save_users()
        print("New admin created successfully. Admin ID:", admin.user_id)

    def login(self):
        """Allow up to MAX_LOGIN_ATTEMPTS tries, then return to the main menu."""
        print("\n========== LOGIN ==========")
        for attempt in range(1, MAX_LOGIN_ATTEMPTS + 1):
            username = input("Username: ").strip()
            password = input("Password: ").strip()
            for user in self.users:
                if user.username == username and user.password == password:
                    # A suspended account must not be able to enter any dashboard.
                    if user.status == "suspended":
                        print("This account has been suspended. Please contact an admin.")
                        return None
                    # Sellers need explicit admin approval before using seller features.
                    if isinstance(user, Seller) and user.status != "approved":
                        print("Seller account is", user.status + ". Please wait for admin approval.")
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

        with open("categories.csv", "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            for row in reader:
                category = row.get("category", "").strip()

                if category:
                    self.categories.add(category)


    def save_categories(self):
        """Save categories in alphabetical order."""

        with open("categories.csv", "w", newline="", encoding="utf-8") as file:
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

        with open("products.csv", "r", newline="", encoding="utf-8") as file:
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
                            raise ValueErrorr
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

        with open("carts.csv", "r", newline="", encoding="utf-8") as file:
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

        with open("carts.csv", "w", newline="", encoding="utf-8") as file:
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

        with open("orders.csv", "a", newline="", encoding="utf-8") as file:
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

        with open("orders.csv", "r", newline="", encoding="utf-8") as file:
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

    def cancel_order(self, customer):
        """Cancel a customer order (only while it is still 'Placed') and restore its stock."""
        grouped = {}
        for row in self.read_order_records():
            if row[1] == customer.username:
                grouped.setdefault(row[0], []).append(row)
        if not grouped:
            print("You have no orders.")
            return
        print("\n========== YOUR ORDERS ==========")
        for order_id, rows in grouped.items():
            print(order_id, "|", rows[0][9])
        order_id = input("Order ID to cancel: ").strip()
        rows = grouped.get(order_id)
        if not rows:
            print("Order not found.")
            return
        status = rows[0][9]
        if status == "Cancelled":
            print("This order is already cancelled.")
            return
        if status != "Placed":
            print("This order is", status + " and can no longer be cancelled.")
            print("Please contact an admin if you need help.")
            return
        if input("Cancel order " + order_id + "? (y/n): ").strip().lower() != "y":
            print("Cancellation aborted.")
            return
        for row in rows:
            product = self.find_product(row[2])
            if product:
                product.restock(int(row[6]))
        self.save_products()
        self.rewrite_order_status(order_id, "Cancelled")
        print("Order cancelled and available stock restored.")


    def rewrite_order_status(self, order_id, status):
        """Safely update all records belonging to an order."""

        headers = [
            "order_id", "customer_username", "product_id",
            "product_name", "category", "seller_name",
            "quantity", "price", "subtotal", "status"
        ]

        records = self.read_order_records()

        for row in records:
            if row[0] == order_id:
                row[9] = status

        write_csv_safely("orders.csv", headers, records)


    def save_payment(self, order, method):
        """Append a payment record to the CSV file."""

        with open("payments.csv", "a", newline="", encoding="utf-8") as file:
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

    

    def purchase(self, customer, cart):
        """Validate and process a purchase with rollback for failed file saves."""

        self.remove_unavailable_items(cart)

        if not cart.items:
            print("Your cart is empty.")
            return

        # Validate all stock before accepting payment.
        for item in cart.items:
            if item.quantity <= 0:
                print("Invalid cart quantity.")
                return

            if item.quantity > item.product.get_stock():
                print("Insufficient stock for:", item.product.name)
                return

        cart.display()

        print("\n========== PAYMENT ==========")
        print("1. Card payment")
        print("2. Cash payment")

        choice = input("Choose payment method: ").strip()

        if choice == "1":
            payment = CardPayment()
            method = "Card"
        elif choice == "2":
            payment = CashPayment()
            method = "Cash"
        else:
            print("Invalid payment option.")
            return

        total = cart.calculate_total()

        if not process_payment(payment, total):
            print("Payment failed.")
            return

        # Preserve the original stock values for rollback.
        original_stock = [
            (item.product, item.product.get_stock())
            for item in cart.items
        ]

        order = Order(
            "ORD" + str(self.count_order_lines() + 1),
            customer,
            cart
        )

        try:
            # Reduce stock in memory.
            for item in cart.items:
                item.product.reduce_stock(item.quantity)

            # Save the updated data.
            self.save_products()
            self.save_order(order)
            self.save_payment(order, method)

        except (OSError, ValueError, csv.Error) as error:
            # Restore stock in memory if a save fails.
            for product, old_stock in original_stock:
                product.set_stock(old_stock)

            # Save the restored stock where possible.
            try:
                self.save_products()
            except OSError:
                print("WARNING: Stock rollback could not be saved.")

            print("Purchase could not be completed:", error)
            print("Please check the saved records.")
            return

        print("\nPurchase completed successfully!")
        order.display()

        cart.items.clear()
        self.save_carts()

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
        with open("reviews.csv", "r", newline="", encoding="utf-8") as file:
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

        with open("reviews.csv", "a", newline="", encoding="utf-8") as file:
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

        with open("reviews.csv", "r", newline="", encoding="utf-8") as file:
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
        with open("complaints.csv", "a", newline="", encoding="utf-8") as file:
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

        with open("complaints.csv", "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            return sum(1 for row in reader)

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
                                else:
                                    print("Price must be positive; unchanged.")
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
        with open("complaints.csv", "r", newline="", encoding="utf-8") as file:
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

        with open("complaints.csv", "w", newline="", encoding="utf-8") as file:
            headers = [
                "complaint_id", "username", "subject",
                "message", "status"
            ]

            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

        print("Complaint marked as resolved." if found else "Complaint not found.")

    def sales_report(self, seller_filter=None):
        """Calculate sales totals and display product, seller, and category summaries."""
        product_sales = {}
        seller_sales = {}
        category_sales = {}
        total_revenue = 0
        total_items = 0
        for row in self.read_order_records():
            if row[9] == "Cancelled":
                continue
            seller_name = row[5]
            if seller_filter is not None and seller_name != seller_filter:
                continue
            try:
                amount = float(row[8])
            except ValueError:
                continue
            product_sales[row[3]] = product_sales.get(row[3], 0) + amount
            seller_sales[seller_name] = seller_sales.get(seller_name, 0) + amount
            category_sales[row[4]] = category_sales.get(row[4], 0) + amount
            total_revenue += amount
            total_items += 1

        # Printed once, after all records are totalled
        print("\n========== SALES ANALYTICS ==========")
        print("Total revenue: Rs.", format(total_revenue, ".2f"))
        print("Order line items:", total_items)
        print("\nSALES BY PRODUCT")
        self.display_chart(product_sales)
        print("\nSALES BY SELLER")
        self.display_chart(seller_sales)
        print("\nSALES BY CATEGORY")
        self.display_chart(category_sales)

    
    def display_chart(self, data):
        """Display a sorted and proportionally scaled terminal bar chart."""

        if not data:
            print("No sales available.")
            return

        maximum = max(data.values())

        if maximum <= 0:
            print("No positive sales available.")
            return

        # Display the highest-selling entries first.
        sorted_data = sorted(
            data.items(),
            key=lambda item: item[1],
            reverse=True
        )

        print("-" * 65)

        for name, amount in sorted_data:
            bar_length = int((amount / maximum) * 40)

            # Ensure a positive amount remains visible.
            if amount > 0:
                bar_length = max(1, bar_length)

            bars = "#" * bar_length

            print(
                f"{name[:18]:18} | "
                f"Rs.{amount:10.2f} | "
                f"{bars}"
            )

        print("-" * 65)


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

# ============================================================
# 2. CUSTOMER MENU
# ============================================================

def customer_menu(marketplace, customer):
    """Run the customer menu until the customer chooses to log out."""
    cart = marketplace.get_cart(customer)
    while True:
        customer.dashboard()
        choice = input("Choose an option: ").strip()
        if choice == "1":
            marketplace.display_products()
            product_id = input("\nProduct ID to add to cart: ").strip()
            product = marketplace.find_product(product_id)
            if product is None:
                print("Product not found.")
                continue
            quantity = get_positive_integer("Quantity: ")
            if quantity is not None:
                try:
                    cart.add_item(product, quantity)
                    marketplace.save_carts()
                    print("Added to cart.")
                except ValueError as error:
                    print("Error:", error)
        elif choice == "2":
            marketplace.search_products()
        elif choice == "3":
            marketplace.remove_unavailable_items(cart)
            cart.display()
            if cart.items:
                print("1. Remove item")
                print("2. Checkout")
                print("0. Back")
                action = input("Choose: ").strip()
                if action == "1":
                    product_id = input("Product ID to remove: ").strip()
                    if cart.remove_item(product_id):
                        marketplace.save_carts()
                        print("Item removed.")
                    else:
                        print("Item not found in cart.")
                elif action == "2":
                    marketplace.purchase(customer, cart)
        elif choice == "4":
            marketplace.view_customer_orders(customer)
        elif choice == "5":
            marketplace.cancel_order(customer)
        elif choice == "6":
            marketplace.write_review(customer)
        elif choice == "7":
            marketplace.submit_complaint(customer)
        elif choice == "8":
            marketplace.view_reviews()
        elif choice == "0":
            marketplace.save_carts()
            break
        else:
            print("Invalid choice.")

# ============================================================
# 3. SELLER MENU
# ============================================================

def seller_menu(marketplace, seller):
    """Run the approved seller menu until the seller chooses to log out."""
    while True:
        seller.dashboard()
        if seller.status != "approved":
            break
        choice = input("Choose an option: ").strip()
        if choice == "1":
            marketplace.display_seller_products(seller)
        elif choice == "2":
            marketplace.add_product(seller)
        elif choice == "3":
            marketplace.edit_product(seller)
        elif choice == "4":
            marketplace.delete_product(seller)
        elif choice == "5":
            marketplace.restock_product(seller)
        elif choice == "6":
            marketplace.seller_orders(seller)
        elif choice == "7":
            marketplace.sales_report(seller.username)
        elif choice == "0":
            break
        else:
            print("Invalid choice.")

# ============================================================
# 4. ADMIN MENU
# ============================================================

def admin_menu(marketplace, admin):
    """Run the administrator menu until the administrator chooses to log out."""
    while True:
        admin.dashboard()
        choice = input("Choose an option: ").strip()
        if choice == "1":
            marketplace.manage_users()
        elif choice == "2":
            marketplace.manage_sellers()
        elif choice == "3":
            marketplace.admin_manage_products()
        elif choice == "4":
            marketplace.manage_categories()
        elif choice == "5":
            marketplace.manage_orders()
        elif choice == "6":
            marketplace.manage_complaints()
        elif choice == "7":
            marketplace.sales_report()
        elif choice == "8":
            marketplace.create_admin()
        elif choice == "0":
            break
        else:
            print("Invalid choice.")

# ============================================================
# 5. MAIN PROGRAM - RUNTIME POLYMORPHISM
# ============================================================

def main():
    """Start the marketplace, handle login and registration, and route users by role."""
    marketplace = Marketplace()
    while True:
        print("\n")
        print("SIGN IN")
        print("        ==================== ")
        print("        | 1. Log In        | ")
        print("        | 2. Sign Up       | ")
        print("        | 3. Exit.         | ")
        print("        ====================")
        print("\n ")
        choice = input("      | Choose an option: | ").strip()
        if choice == "1":
            user = marketplace.login()
            if user is None:
                continue
            if isinstance(user, Customer):
                customer_menu(marketplace, user)
            elif isinstance(user, Seller):
                seller_menu(marketplace, user)
            elif isinstance(user, Admin):
                admin_menu(marketplace, user)
        elif choice == "2":
            marketplace.register()
        elif choice == "3":
            marketplace.save_carts()
            print("Thank you for using Purano Dukan Marketplace!")
            break
        else:
            print("Invalid choice.")


# ============================================================
# PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
