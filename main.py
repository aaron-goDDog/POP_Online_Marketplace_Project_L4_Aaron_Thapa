import csv
import math
import os

"""created tuples to store valid values."""
USER_ROLES = ("customer", "seller", "admin")
MAX_LOGIN_ATTEMPTS = 3

def clean_field(value):
    """Remove unwanted surrounding whitespace and normalise newlines."""
    return str(value).replace("\r", " ").replace("\n", " ").strip()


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

def process_payment(payment_method, amount):
    """Using Duck typing: any object with a pay(amount) method can be used."""
    """This function does not check the payment class; it simply calls its shared pay() method."""
    return payment_method.pay(amount)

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
