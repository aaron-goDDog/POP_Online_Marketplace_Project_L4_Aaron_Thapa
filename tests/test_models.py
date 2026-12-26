"""Automated unit tests for the marketplace model classes and safe CSV writing.

Run from the project folder with:
    python -m unittest discover -s tests -t . -v
"""

import contextlib
import csv
import io
import os
import tempfile
import unittest
from unittest import mock

from models.cart import Cart
from models.order import Order, OrderItem
from models.payment import CardPayment, CashPayment, process_payment
from models.product import Product
from models.user import Admin, Customer, Seller
from storage import csv_storage


def make_product(product_id="P001", price=100.0, stock=10, seller=None):
    """Build a product owned by a test seller."""
    seller = seller or Seller("U002", "SellerA", "pw")
    return Product(product_id, "Keyboard", "Electronics", price, stock, seller)


def captured_output(function, *args):
    """Run a function and return everything it printed."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        function(*args)
    return buffer.getvalue()


class TestProduct(unittest.TestCase):
    """Product stock rules (encapsulation)."""

    def test_reduce_stock_normal(self):
        product = make_product(stock=10)
        product.reduce_stock(3)
        self.assertEqual(product.get_stock(), 7)

    def test_reduce_stock_more_than_available_is_rejected(self):
        product = make_product(stock=5)
        with self.assertRaises(ValueError):
            product.reduce_stock(6)
        self.assertEqual(product.get_stock(), 5)

    def test_reduce_stock_zero_or_negative_is_rejected(self):
        product = make_product(stock=5)
        for bad_quantity in (0, -1):
            with self.assertRaises(ValueError):
                product.reduce_stock(bad_quantity)
        self.assertEqual(product.get_stock(), 5)

    def test_restock_adds_and_rejects_zero(self):
        product = make_product(stock=5)
        product.restock(5)
        self.assertEqual(product.get_stock(), 10)
        with self.assertRaises(ValueError):
            product.restock(0)

    def test_set_stock_rejects_negative(self):
        product = make_product(stock=5)
        product.set_stock(0)
        self.assertEqual(product.get_stock(), 0)
        with self.assertRaises(ValueError):
            product.set_stock(-1)

    def test_stock_attribute_is_private(self):
        product = make_product(stock=5)
        self.assertFalse(hasattr(product, "__stock"))


class TestCart(unittest.TestCase):
    """Cart rules: stock limits, merging and totals."""

    def setUp(self):
        self.cart = Cart(Customer("U003", "CustomerA", "pw"))
        self.keyboard = make_product("P001", price=2500.0, stock=10)
        self.pen = make_product("P002", price=50.0, stock=20)

    def test_add_item_creates_a_line(self):
        self.cart.add_item(self.keyboard, 2)
        self.assertEqual(len(self.cart.items), 1)
        self.assertEqual(self.cart.items[0].quantity, 2)

    def test_adding_same_product_merges_into_one_line(self):
        self.cart.add_item(self.keyboard, 2)
        self.cart.add_item(self.keyboard, 3)
        self.assertEqual(len(self.cart.items), 1)
        self.assertEqual(self.cart.items[0].quantity, 5)

    def test_quantity_above_stock_is_rejected(self):
        with self.assertRaises(ValueError):
            self.cart.add_item(self.keyboard, 11)
        self.assertEqual(self.cart.items, [])

    def test_merged_quantity_above_stock_is_rejected(self):
        self.cart.add_item(self.keyboard, 6)
        with self.assertRaises(ValueError):
            self.cart.add_item(self.keyboard, 5)
        self.assertEqual(self.cart.items[0].quantity, 6)

    def test_quantity_equal_to_stock_is_allowed(self):
        self.cart.add_item(self.keyboard, 10)
        self.assertEqual(self.cart.items[0].quantity, 10)

    def test_zero_or_negative_quantity_is_rejected(self):
        for bad_quantity in (0, -1):
            with self.assertRaises(ValueError):
                self.cart.add_item(self.keyboard, bad_quantity)
        self.assertEqual(self.cart.items, [])

    def test_remove_item(self):
        self.cart.add_item(self.keyboard, 1)
        self.assertTrue(self.cart.remove_item("P001"))
        self.assertFalse(self.cart.remove_item("P999"))
        self.assertEqual(self.cart.items, [])

    def test_calculate_total(self):
        self.cart.add_item(self.keyboard, 2)   # 2 x 2500
        self.cart.add_item(self.pen, 3)        # 3 x 50
        self.assertEqual(self.cart.calculate_total(), 5150.0)


class TestOrder(unittest.TestCase):
    """Orders copy the cart and keep the price paid."""

    def setUp(self):
        self.customer = Customer("U003", "CustomerA", "pw")
        self.keyboard = make_product("P001", price=2500.0, stock=10)
        self.cart = Cart(self.customer)
        self.cart.add_item(self.keyboard, 2)

    def test_order_copies_cart_items_and_starts_as_placed(self):
        order = Order("ORD1", self.customer, self.cart)
        self.assertEqual(order.status, "Placed")
        self.assertEqual(len(order.items), 1)
        self.assertEqual(order.calculate_total(), 5000.0)

    def test_order_item_keeps_the_price_paid(self):
        item = OrderItem(self.keyboard, 2)
        self.keyboard.price = 9999.0           # seller changes the price later
        self.assertEqual(item.price, 2500.0)
        self.assertEqual(item.subtotal(), 5000.0)


class TestPaymentAndPolymorphism(unittest.TestCase):
    """Duck typing for payments and polymorphism for dashboards."""

    def test_process_payment_accepts_card_and_cash(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(process_payment(CardPayment(), 100.0))
            self.assertTrue(process_payment(CashPayment(), 100.0))

    def test_process_payment_accepts_any_object_with_pay(self):
        class WalletPayment:                    # no shared parent class
            def pay(self, amount):
                return amount > 0
        self.assertTrue(process_payment(WalletPayment(), 50.0))
        self.assertFalse(process_payment(WalletPayment(), 0))

    def test_each_role_shows_its_own_dashboard(self):
        customer = captured_output(Customer("U3", "c", "pw").dashboard)
        seller = captured_output(Seller("U2", "s", "pw").dashboard)
        admin = captured_output(Admin("U1", "a", "pw").dashboard)
        self.assertIn("CUSTOMER DASHBOARD", customer)
        self.assertIn("SELLER DASHBOARD", seller)
        self.assertIn("ADMIN DASHBOARD", admin)


class TestSafeCsvWriting(unittest.TestCase):
    """write_csv_safely must never leave a half-written file behind."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        patcher = mock.patch.object(csv_storage, "DATA_DIR", self.folder.name)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "test.csv")

    def read_rows(self):
        with open(self.path, newline="", encoding="utf-8") as file:
            return list(csv.reader(file))

    def test_writes_header_and_rows(self):
        csv_storage.write_csv_safely("test.csv", ["a", "b"], [["1", "2"], ["3", "4"]])
        self.assertEqual(self.read_rows(), [["a", "b"], ["1", "2"], ["3", "4"]])

    def test_values_with_commas_and_quotes_are_kept(self):
        csv_storage.write_csv_safely("test.csv", ["note"], [['Pen, blue "fine"']])
        self.assertEqual(self.read_rows()[1], ['Pen, blue "fine"'])

    def test_failed_write_keeps_the_original_file_and_removes_the_temp_file(self):
        csv_storage.write_csv_safely("test.csv", ["a"], [["original"]])
        with mock.patch.object(csv_storage.os, "replace", side_effect=OSError("disk error")):
            with self.assertRaises(OSError):
                csv_storage.write_csv_safely("test.csv", ["a"], [["new"]])
        self.assertEqual(self.read_rows(), [["a"], ["original"]])
        self.assertEqual(os.listdir(self.folder.name), ["test.csv"])


if __name__ == "__main__":
    unittest.main()