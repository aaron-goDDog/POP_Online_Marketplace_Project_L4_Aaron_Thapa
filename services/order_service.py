
import csv

from models.order import Order
from models.payment import CardPayment, CashPayment, process_payment
from storage.csv_storage import write_csv_safely


class OrderService:
    """Handles purchasing and cancelling orders."""

    def __init__(self, marketplace):
        def __init__(self, marketplace):
        """Keep a reference to the marketplace so the service can use its data."""
        self.marketplace = marketplace

    # ==================================================
    # PURCHASE
    # ==================================================

    def purchase(self, customer, cart):
        """Validate and process a purchase."""

        self.marketplace.remove_unavailable_items(cart)

        if not cart.items:
            print("Your cart is empty.")
            return

        # Validate cart quantities and stock before payment.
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

        # Store original stock values in case saving fails.
        original_stock = [
            (item.product, item.product.get_stock())
            for item in cart.items
        ]

        # Preserve cart contents until the purchase is saved.
        original_cart_items = list(cart.items)

        order = Order(
            "ORD" + str(self.marketplace.count_order_lines() + 1),
            customer,
            cart
        )

        try:
            # Reduce stock.
            for item in cart.items:
                item.product.reduce_stock(item.quantity)

            # Save purchase records.
            self.marketplace.save_products()
            self.marketplace.save_order(order)
            self.marketplace.save_payment(order, method)

            # Clear and save the customer's cart.
            cart.items.clear()
            self.marketplace.save_carts()

        except (OSError, ValueError, csv.Error) as error:

            # Restore stock in memory.
            for product, old_stock in original_stock:
                product.set_stock(old_stock)

            # Restore cart contents in memory.
            cart.items = original_cart_items

            # Try to save the restored stock and cart.
            try:
                self.marketplace.save_products()
                self.marketplace.save_carts()

            except (OSError, ValueError, csv.Error):
                print("WARNING: Rollback could not be fully saved.")

            print("\nPurchase could not be completed:", error)
            print("Please check the saved records.")
            return

        print("\nPurchase completed successfully!")
        order.display()

    # ==================================================
    # CANCEL ORDER
    # ==================================================

    def cancel_order(self, customer):
        """Cancel a placed order and restore its product stock."""

        grouped = {}

        # Get the customer's order records.
        for row in self.marketplace.read_order_records():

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
            print(
                "This order is",
                status + " and can no longer be cancelled."
            )
            print("Please contact an admin if you need help.")
            return

        confirmation = input(
            "Cancel order " + order_id + "? (y/n): "
        ).strip().lower()

        if confirmation != "y":
            print("Cancellation aborted.")
            return

        # Preserve stock values in case saving fails.
        original_stock = []

        for row in rows:

            product = self.marketplace.find_product(row[2])

            if product:
                original_stock.append(
                    (product, product.get_stock())
                )

        try:
            # Restore stock for every product in the order.
            for row in rows:

                product = self.marketplace.find_product(row[2])

                if product:
                    product.restock(int(row[6]))

            # Save restored stock and update order status.
            self.marketplace.save_products()
            self.rewrite_order_status(order_id, "Cancelled")

        except (OSError, ValueError, csv.Error) as error:

            # Restore the original stock values.
            for product, old_stock in original_stock:
                product.set_stock(old_stock)

            try:
                self.marketplace.save_products()

            except (OSError, ValueError, csv.Error):
                print("WARNING: Stock rollback could not be saved.")

            print("Order cancellation failed:", error)
            return

        print("Order cancelled and available stock restored.")

    # ==================================================
    # REWRITE ORDER STATUS
    # ==================================================

    def rewrite_order_status(self, order_id, status):
        """Update the status of every record belonging to an order."""

        headers = [
            "order_id",
            "customer_username",
            "product_id",
            "product_name",
            "category",
            "seller_name",
            "quantity",
            "price",
            "subtotal",
            "status"
        ]

        records = self.marketplace.read_order_records()

        order_found = False

        for row in records:

            if row[0] == order_id:
                row[9] = status
                order_found = True

        if not order_found:
            raise ValueError("Order ID not found: " + order_id)

        write_csv_safely(
            "orders.csv",
            headers,
            records
        )
