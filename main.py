USER_ROLES = ("customer", "seller", "admin") #created tuples to store valid values.

class User:
    def __init__(self, user_id, username, password, status="approved"): 
        #Created constructor for User class to store account details shared by all users

        self.user_id = user_id
        self.username = username
        self.password = password
        self.status = status

    def dashboard(self):
    # Each subclass overrides this method so the same call displays a role-specific menu.
        print("General user dashboard")

class Seller(User):
    def dashboard(self):
    # Also used Inheritance and runtime polymorphism by overriding the dashboard() method so each user role displays its own dashboard.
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
    # Using Inheritance and run time polymorphism same as seller class.
        print("\n========== CUSTOMER DASHBOARD ==========")
        print("Welcome,", self.username)
        print("1. Browse products")
        print("2. Search products")
        print("3. View shopping cart")
        print("4. View my orders")
        print("5. Cancel an order")
        print("6. Write a product review")
        print("7. Submit a complaint")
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
    # Storing the account details shared by all user roles.
        self.product_id = product_id
        self.name = name
        self.category = category
        self.price = price
        self.description = description
        self.seller = seller                 # Used Association
        self.__stock = stock                 # Used Encapsulation

    def get_stock(self):
    # Returning stock through a method instead of allowing other classes to edit the attribute.
        return self.__stock

    def reduce_stock(self, quantity):
    # Checks the requested quantity before changing the private stock value.
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
        if quantity > self.__stock:
            raise ValueError("Insufficient stock.")
        self.__stock -= quantity

    def restock(self, quantity):
    # Increases the private stock only when a positive quantity is supplied.
        if quantity <= 0:
            raise ValueError("Restock quantity must be greater than zero.")
        self.__stock += quantity

    def set_stock(self, quantity):
    # Keeps stock valid by preventing it from becoming negative.
        if quantity < 0:
            raise ValueError("Stock cannot be negative.")
        self.__stock = quantity

    def display(self):
    # Show the saved product/order details in a consistent readable layout.
        print(
            f"{self.product_id} | {self.name} | {self.category} | "
            f"Rs.{self.price:.2f} | Stock: {self.__stock} | "
            f"Seller: {self.seller.username}"
        )



