
class ReportService:
    """Calculates and displays sales reports."""

    def __init__(self, marketplace):
        """Keep a reference to the marketplace so reports can read its order data."""
        self.marketplace = marketplace

    # ==================================================
    # SALES REPORT
    # ==================================================

    def sales_report(self, seller_filter=None):
        """Calculate and display sales, revenue and product summaries."""

        product_sales = {}
        seller_sales = {}
        category_sales = {}
        product_quantities = {}

        total_revenue = 0
        total_items = 0

        # Read saved order records.
        for row in self.marketplace.read_order_records():

            # Ignore cancelled orders.
            if row[9] == "Cancelled":
                continue

            seller_name = row[5]

            # Filter sales when a seller requests their own report.
            if seller_filter is not None and seller_name != seller_filter:
                continue

            try:
                product_name = row[3]
                category = row[4]
                quantity = int(row[6])
                subtotal = float(row[8])

                if quantity <= 0 or subtotal < 0:
                    continue

            except (ValueError, IndexError):
                continue

            # Calculate revenue by product.
            product_sales[product_name] = (
                product_sales.get(product_name, 0) + subtotal
            )

            # Calculate revenue by seller.
            seller_sales[seller_name] = (
                seller_sales.get(seller_name, 0) + subtotal
            )

            # Calculate revenue by category.
            category_sales[category] = (
                category_sales.get(category, 0) + subtotal
            )

            # Calculate quantity sold by product.
            product_quantities[product_name] = (
                product_quantities.get(product_name, 0) + quantity
            )

            total_revenue += subtotal
            total_items += quantity

        # Display report.
        print("\n========== SALES ANALYTICS ==========")

        print("Total revenue: Rs.", format(total_revenue, ".2f"))
        print("Total items sold:", total_items)

        print("\n========== SALES BY PRODUCT ==========")
        self.display_chart(product_sales)

        print("\n========== SALES BY SELLER ==========")
        self.display_chart(seller_sales)

        print("\n========== SALES BY CATEGORY ==========")
        self.display_chart(category_sales)

        print("\n========== PRODUCT SALES SUMMARY ==========")
        self.product_sales_summary(
            product_sales,
            product_quantities
        )

    # ==================================================
    # REVENUE CALCULATIONS
    # ==================================================

    def calculate_total_revenue(self, seller_filter=None):
        """Calculate total revenue without displaying the report."""

        total_revenue = 0

        for row in self.marketplace.read_order_records():

            if row[9] == "Cancelled":
                continue

            if seller_filter is not None and row[5] != seller_filter:
                continue

            try:
                total_revenue += float(row[8])

            except (ValueError, IndexError):
                continue

        return total_revenue

    # ==================================================
    # SALES CHART
    # ==================================================

    def display_chart(self, data):
        """Generate a proportional text-based sales bar chart."""

        if not data:
            print("No sales available.")
            return

        # Find the highest revenue.
        max_amount = max(data.values())

        for name, amount in data.items():

            # Scale bars proportionally, with a maximum of 50 hashes.
            bar_length = int((amount / max_amount) * 50)

            bars = "#" * bar_length

            print(
                f"{name:20} "
                f"Rs.{amount:10.2f} "
                f"{bars}"
            )

    # ==================================================
    # PRODUCT SALES SUMMARY
    # ==================================================

    def product_sales_summary(self, product_sales, product_quantities):
        """Display revenue and quantity sold for each product."""

        if not product_sales:
            print("No product sales available.")
            return

        for product_name, revenue in product_sales.items():

            quantity = product_quantities.get(product_name, 0)

            print(
                f"{product_name:20} | "
                f"Quantity sold: {quantity} | "
                f"Revenue: Rs.{revenue:.2f}"
            )
