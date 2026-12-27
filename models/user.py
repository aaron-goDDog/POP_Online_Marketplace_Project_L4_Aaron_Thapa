class User:
    """Base class for all accounts in the marketplace."""
    def __init__(self, user_id, username, password, status="approved", must_change_password=False):
        """Created constructor for User class to store account details shared by all users"""

        self.user_id = user_id
        self.username = username
        self.password = password
        self.status = status
        self.must_change_password = must_change_password

    def dashboard(self):
        """ Each subclass overrides this method so the same call displays a role-specific menu."""
        print("General user dashboard")

class Seller(User):
    """A seller who can manage products once approved by an admin."""
    def dashboard(self):
        """Display the seller dashboard menu."""
        print("")
        print("|============= SELLER DASHBOARD ==============|")
        print(f" Welcome {self.username}          ")

        if self.status != "approved":
            print("+----------------------------------------------+")
            print(f"| Account Status: {self.status.upper():<27}|")
            print("| Your account requires admin approval.        |")
            print("| 0. Logout                                    |")
            print("+----------------------------------------------+")
            return

        print("+----------------------------------------------+")
        print("| 1. View my products                          |")
        print("| 2. Add product                               |")
        print("| 3. View/Edit product                         |")
        print("| 4. Delete product                            |")
        print("| 5. Restock product                           |")
        print("| 6. View my orders                            |")
        print("| 7. View sales report                         |")
        print("| 8. Change password                           |")
        print("| 0. Logout                                    |")
        print("+----------------------------------------------+")

class Customer(User):
    """A customer who can browse, buy, review and complain."""
    def dashboard(self):
        """ Using Inheritance and run time polymorphism same as seller class."""
        print("")
        print("|============ CUSTOMER DASHBOARD ============|")
        print(f" Welcome {self.username}         ")
        print("+--------------------------------------------+")
        print("| 1. Browse products                         |")
        print("| 2. Search products                         |")
        print("| 3. View shopping cart                      |")
        print("| 4. View my orders                          |")
        print("| 5. Cancel an order                         |")
        print("| 6. Write a product review                  |")
        print("| 7. Submit a complaint                      |")
        print("| 8. View product reviews                    |")
        print("| 9. Change password                         |")
        print("| 0. Logout                                  |")
        print("+--------------------------------------------+")

class Admin(User):
    """An administrator who manages users, products, orders and complaints."""
    def dashboard(self):
        """Display the admin dashboard menu."""
        print("")
        print("|============== ADMIN DASHBOARD ==============|")
        print(f" Welcome {self.username}          ")
        print("+----------------------------------------------+")
        print("| 1. View all users                            |")
        print("| 2. Approve/reject seller accounts            |")
        print("| 3. View, edit or delete products             |")
        print("| 4. Manage categories                         |")
        print("| 5. View/manage orders                        |")
        print("| 6. View complaints                           |")
        print("| 7. View sales report                         |")
        print("| 8. Create new admin                          |")
        print("| 9. Change my password                        |")
        print("| 10. Manage password reset requests           |")
        print("| 0. Logout                                    |")
        print("+----------------------------------------------+")