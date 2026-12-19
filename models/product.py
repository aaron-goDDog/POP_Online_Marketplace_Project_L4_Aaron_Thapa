class Product:
    """A product for sale, owned by a seller, with private stock."""
    def __init__(self, product_id, name, category, price, stock,
                 seller, description="No description provided."):
        """Store the product details and keep the stock level private."""
        self.product_id = product_id
        self.name = name
        self.category = category
        self.price = price
        self.description = description
        self.seller = seller                 #Used Association
        self.__stock = stock                 #Used Encapsulation

    def get_stock(self):
        """Return the current stock through a method instead of letting other classes edit the attribute."""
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