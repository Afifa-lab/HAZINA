def cart_count(request):
    cart = request.session.get('cart', {})
    total_quantity = 0

    if isinstance(cart, dict):
        for item in cart.values():
            if isinstance(item, dict):
                qty = item.get('quantity', 0)
                if isinstance(qty, int) and qty > 0:
                    total_quantity += qty

    return {'cart_item_count': total_quantity}
