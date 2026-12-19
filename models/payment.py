
class CardPayment:
    """Payment method that records a card payment."""
    def pay(self, amount):
        """Record a card payment."""
        print(f"Card payment recorded: Rs.{amount:.2f}")
        return True


class CashPayment:
    """Payment method that records a cash payment."""
    def pay(self, amount):
        """Record a cash payment."""
        print(f"Cash payment recorded: Rs.{amount:.2f}")
        return True


def process_payment(payment, amount):
    """
    Process a payment using the pay() method.

    This uses duck typing because any payment object
    with a compatible pay() method can be accepted.
    """
    return payment.pay(amount)
