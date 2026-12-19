class Cart:
    """A customer's shopping cart holding a list of CartItem objects."""
    def __init__(self, customer):
        """Create an empty cart that belongs to one customer."""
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
        """Print every cart line and the cart total."""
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
    """One product and its quantity inside a cart."""
    def __init__(self, product, quantity):
        """Store the product and how many of it are in the cart."""
        self.product = product
        self.quantity = quantity

    def subtotal(self):
        """Return the price multiplied by the quantity for this line."""
        return self.product.price * self.quantity
