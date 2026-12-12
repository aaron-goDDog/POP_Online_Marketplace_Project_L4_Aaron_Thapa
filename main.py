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
