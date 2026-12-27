from models.user import Customer, Seller, Admin
from services.marketplace import Marketplace


def get_positive_integer(prompt):
    """Read a positive whole number from the user."""
    try:
        number = int(input(prompt))
        if number <= 0:
            print("Please enter a positive whole number.")
            return None
        return number
    except ValueError:
        print("Please enter a valid whole number.")
        return None


def customer_menu(marketplace, customer):
    """Display the customer menu and handle the customer's choices."""
    cart = marketplace.get_cart(customer)

    while True:
        customer.dashboard()
        choice = input("Choose an option: ").strip()

        if choice == "1":
            marketplace.display_products()
            product_id = input("\nProduct ID to add to cart: ").strip()
            product = marketplace.find_product(product_id)

            if product is None:
                print("Product not found.")
                continue

            quantity = get_positive_integer("Quantity: ")
            if quantity is not None:
                try:
                    cart.add_item(product, quantity)
                    marketplace.save_carts()
                    print("Added to cart.")
                except ValueError as error:
                    print("Error:", error)

        elif choice == "2":
            marketplace.search_products()

        elif choice == "3":
            marketplace.remove_unavailable_items(cart)
            cart.display()

            if cart.items:
                print("1. Remove item")
                print("2. Checkout")
                print("0. Back")
                action = input("Choose: ").strip()

                if action == "1":
                    product_id = input("Product ID to remove: ").strip()
                    if cart.remove_item(product_id):
                        marketplace.save_carts()
                        print("Item removed.")
                    else:
                        print("Item not found in cart.")

                elif action == "2":
                    marketplace.purchase(customer, cart)

        elif choice == "4":
            marketplace.view_customer_orders(customer)

        elif choice == "5":
            marketplace.cancel_order(customer)

        elif choice == "6":
            marketplace.write_review(customer)

        elif choice == "7":
            marketplace.submit_complaint(customer)

        elif choice == "8":
            marketplace.view_reviews()

        elif choice == "9":
            marketplace.change_own_password(customer)

        elif choice == "0":
            marketplace.save_carts()
            break

        else:
            print("Invalid choice.")


def seller_menu(marketplace, seller):
    """Display the approved seller menu and handle the seller's choices."""
    while True:
        seller.dashboard()

        if seller.status != "approved":
            break

        choice = input("Choose an option: ").strip()

        if choice == "1":
            marketplace.display_seller_products(seller)
        elif choice == "2":
            marketplace.add_product(seller)
        elif choice == "3":
            marketplace.edit_product(seller)
        elif choice == "4":
            marketplace.delete_product(seller)
        elif choice == "5":
            marketplace.restock_product(seller)
        elif choice == "6":
            marketplace.seller_orders(seller)
        elif choice == "7":
            marketplace.sales_report(seller.username)
        elif choice == "8":
            marketplace.change_own_password(seller)
        elif choice == "0":
            break
        else:
            print("Invalid choice.")


def admin_menu(marketplace, admin):
    """Display the administrator menu and handle the administrator's choices."""
    while True:
        admin.dashboard()
        choice = input("Choose an option: ").strip()

        if choice == "1":
            marketplace.manage_users()
        elif choice == "2":
            marketplace.manage_sellers()
        elif choice == "3":
            marketplace.admin_manage_products()
        elif choice == "4":
            marketplace.manage_categories()
        elif choice == "5":
            marketplace.manage_orders()
        elif choice == "6":
            marketplace.manage_complaints()
        elif choice == "7":
            marketplace.sales_report()
        elif choice == "8":
            marketplace.create_admin()
        elif choice == "9":
            marketplace.change_own_password(admin)
        elif choice == "10":
            marketplace.manage_password_requests(admin)
        elif choice == "0":
            break
        else:
            print("Invalid choice.")


def main():
    """Start the marketplace and route logged-in users to their menus."""
    marketplace = Marketplace()

    while True:
        print("")
        print("       PURANO DUKAN ")
        print("*------------------------*")
        print("| SIGN IN                |")
        print("|                        |")
        print("|    *==============*    |")
        print("|    |  1. Log In   |    |")
        print("|    *==============*    |")
        print("|                        |")
        print("|    *==============*    |")
        print("|    |  2. Sign Up  |    |")
        print("|    *==============*    |")
        print("|                        |")
        print("|    *==============*    |")
        print("|    | 3. Forgot PW |    |")
        print("|    *==============*    |")
        print("|                        |")
        print("|    *==============*    |")
        print("|    |  4.  Exit    |    |")
        print("|    *==============*    |")
        print("|                        |")
        print("*------------------------*")

        choice = input("  |Choose an option:| ").strip()

        if choice == "1":
            user = marketplace.login()

            if user is None:
                continue

            if isinstance(user, Customer):
                customer_menu(marketplace, user)
            elif isinstance(user, Seller):
                seller_menu(marketplace, user)
            elif isinstance(user, Admin):
                admin_menu(marketplace, user)

        elif choice == "2":
            marketplace.register()

        elif choice == "3":
            marketplace.submit_password_reset_request()

        elif choice == "4":
            marketplace.save_carts()
            print("Thank you for using Purano Dukaan Marketplace!")
            break

        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
