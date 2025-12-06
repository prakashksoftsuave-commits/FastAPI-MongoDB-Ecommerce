cart = {}

def add_to_cart(pid: str):
    cart[pid] = cart.get(pid, 0) + 1
    return cart

def remove_from_cart(pid: str):
    if pid in cart:
        cart[pid] -= 1
        if cart[pid] <= 0:
            del cart[pid]
    return cart

def get_cart():
    return cart
