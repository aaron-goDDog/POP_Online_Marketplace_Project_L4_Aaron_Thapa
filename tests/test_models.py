"""Automated unit tests for the marketplace model classes, safe CSV writing,
and password hashing / reset flows.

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
from services.auth import hash_password, verify_password, is_hashed
from services.marketplace import Marketplace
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


# ============================================================
# NEW: PASSWORD HASHING TESTS
# ============================================================

class TestPasswordHashing(unittest.TestCase):
    """PBKDF2 hashing: salted, non-plaintext, verifiable, legacy-compatible."""

    def test_hash_is_not_plaintext_and_verifies(self):
        hashed = hash_password("secret123")
        self.assertTrue(is_hashed(hashed))
        self.assertNotIn("secret123", hashed)
        self.assertTrue(verify_password("secret123", hashed))
        self.assertFalse(verify_password("wrong", hashed))

    def test_verify_rejects_legacy_plaintext(self):
        from services.auth import verify_password
        self.assertFalse(verify_password("legacy", "legacy"))

    def test_hash_is_salted(self):
        a = hash_password("samesix")
        b = hash_password("samesix")
        self.assertNotEqual(a, b)
        self.assertTrue(verify_password("samesix", a))
        self.assertTrue(verify_password("samesix", b))

    def test_empty_password_rejected(self):
        with self.assertRaises(ValueError):
            hash_password("")

    def test_malformed_hash_does_not_verify(self):
        self.assertFalse(verify_password("x", "pbkdf2_sha256$bad$nothex$alsonothex"))
    
    def test_short_password_rejected_by_validator(self):
        from services.auth import validate_password_strength
        with self.assertRaises(ValueError):
            validate_password_strength("abc")
        with self.assertRaises(ValueError):
            validate_password_strength("")
        validate_password_strength("sixsix")


# ============================================================
# NEW: PASSWORD RESET FLOW TESTS (needs isolated DATA_DIR)
# ============================================================

class TestPasswordResetFlow(unittest.TestCase):
    """End-to-end reset flow against a temp DATA_DIR."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        patcher = mock.patch.object(csv_storage, "DATA_DIR", self.folder.name)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.folder.cleanup)

        # Marketplace also calls get_data_path via csv_storage.DATA_DIR,
        # but create_files uses a relative "data" path. Patch os.makedirs
        # is NOT needed because our temp dir already exists; just confirm
        # get_data_path picks up the patched DATA_DIR.
        self.marketplace = Marketplace()

        # Silence prints during the tests.
        self._buf = io.StringIO()
        self._ctx = contextlib.redirect_stdout(self._buf)
        self._ctx.__enter__()
        self.addCleanup(self._ctx.__exit__, None, None, None)

    def _admin(self):
        return next(u for u in self.marketplace.users if isinstance(u, Admin))

    def _customer(self):
        return next(u for u in self.marketplace.users if isinstance(u, Customer))

    def test_seed_passwords_are_hashed(self):
        for user in self.marketplace.users:
            self.assertTrue(
                is_hashed(user.password),
                f"Seed password for {user.username} is not hashed",
            )

    def test_change_own_password_rejects_wrong_old(self):
        customer = self._customer()
        old_hash = customer.password
        with mock.patch(
            "builtins.input",
            side_effect=["wrong", "abc123", "abc123"],
        ):
            self.marketplace.change_own_password(customer)
        self.assertEqual(customer.password, old_hash)

    def test_change_own_password_accepts_correct_old(self):
        customer = self._customer()
        with mock.patch(
            "builtins.input",
            side_effect=["customer123", "abc123", "abc123"],
        ):
            self.marketplace.change_own_password(customer)
        self.assertTrue(verify_password("abc123", customer.password))
        self.assertFalse(verify_password("customer123", customer.password))

    def test_change_own_password_rejects_mismatch(self):
        customer = self._customer()
        old_hash = customer.password
        with mock.patch(
            "builtins.input",
            side_effect=["customer123", "abc123", "different"],
        ):
            self.marketplace.change_own_password(customer)
        self.assertEqual(customer.password, old_hash)

    def test_reset_request_then_admin_resolves(self):
        customer = self._customer()

        with mock.patch("builtins.input", side_effect=[customer.username]):
            self.marketplace.submit_password_reset_request()

        rows = self.marketplace.read_password_requests()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "Pending")
        self.assertEqual(rows[0]["username"], customer.username)

        admin = self._admin()
        with mock.patch("builtins.input", side_effect=["R001", "y", "temp456"]):
            self.marketplace.manage_password_requests(admin)

        self.assertTrue(verify_password("temp456", customer.password))
        self.assertTrue(customer.must_change_password)
        resolved = self.marketplace.read_password_requests()[0]
        self.assertEqual(resolved["status"], "Resolved")

    def test_duplicate_reset_request_is_rejected(self):
        customer = self._customer()
        with mock.patch("builtins.input", side_effect=[customer.username]):
            self.marketplace.submit_password_reset_request()
        with mock.patch("builtins.input", side_effect=[customer.username]):
            self.marketplace.submit_password_reset_request()
        rows = self.marketplace.read_password_requests()
        self.assertEqual(len(rows), 1)

    def test_admin_cannot_request_self_reset_via_public_flow(self):
        admin = self._admin()
        with mock.patch("builtins.input", side_effect=[admin.username]):
            self.marketplace.submit_password_reset_request()
        rows = self.marketplace.read_password_requests()
        self.assertEqual(len(rows), 0)

    def test_generic_message_for_unknown_username(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            with mock.patch("builtins.input", side_effect=["no_such_user"]):
                self.marketplace.submit_password_reset_request()
        output = buf.getvalue()
        self.assertIn("If an account", output)
        self.assertNotIn("No account", output)
        self.assertNotIn("not found", output)

    def test_reset_request_requires_identity_confirmation(self):
        customer = self._customer()
        with mock.patch("builtins.input", side_effect=[customer.username]):
            self.marketplace.submit_password_reset_request()

        admin = self._admin()
        with mock.patch("builtins.input", side_effect=["R001", "n"]):
            self.marketplace.manage_password_requests(admin)

        self.assertEqual(
            self.marketplace.read_password_requests()[0]["status"], "Pending"
        )

    def test_reset_marks_must_change_and_login_forces_change(self):
        customer = self._customer()
        with mock.patch("builtins.input", side_effect=[customer.username]):
            self.marketplace.submit_password_reset_request()

        admin = self._admin()
        with mock.patch("builtins.input", side_effect=["R001", "y", "temp456"]):
            self.marketplace.manage_password_requests(admin)

        self.assertTrue(customer.must_change_password)

        with mock.patch("builtins.input", side_effect=["temp456", "newpass1", "newpass1"]):
            self.marketplace.change_own_password(customer)

        self.assertFalse(customer.must_change_password)
        self.assertTrue(verify_password("newpass1", customer.password))


if __name__ == "__main__":
    unittest.main()