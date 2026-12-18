class CardPayment:
    def pay(self, amount):
        """ Both payment classes expose the same method, allowing either to be used interchangeably."""
        print(f"Card payment recorded: Rs.{amount:.2f}")
        return True


class CashPayment:
    def pay(self, amount):
        print(f"Cash payment recorded: Rs.{amount:.2f}")
        return True

