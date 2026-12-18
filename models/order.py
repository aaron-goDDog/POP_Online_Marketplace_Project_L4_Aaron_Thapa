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
