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

class Customer(User):
    def dashboard(self):
    # Created a basic menu/dashboard for customers where each customer                                              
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
