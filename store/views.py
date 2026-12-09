
import uuid
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db import connection, transaction
from django.db.models import F
from django.shortcuts import render, get_object_or_404, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from .forms import RegisterForm, CheckoutForm
from .models import Product, Order, OrderItem


CART_SESSION_KEY = 'cart'


def _get_cart(request):
    cart = request.session.get(CART_SESSION_KEY, {})
    if not isinstance(cart, dict):
        return {}
    return cart


def _save_cart(request, cart):
    request.session[CART_SESSION_KEY] = cart
    request.session.modified = True


def home(request):
    products = Product.objects.filter(is_featured=True)
    return render(request, 'store/home.html', {'products': products})


def product_list(request):
    category_map = dict(Product.CATEGORY_CHOICES)
    selected_category = request.GET.get('category', '').strip().lower()
    products = Product.objects.all().order_by('-created_at', 'id')

    if selected_category in category_map:
        products = products.filter(category=selected_category)
        active_category_label = category_map[selected_category]
    else:
        selected_category = ''
        active_category_label = 'All Products'

    return render(
        request,
        'store/product_list.html',
        {
            'products': products,
            'categories': Product.CATEGORY_CHOICES,
            'selected_category': selected_category,
            'active_category_label': active_category_label,
        }
    )


def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    return render(
        request,
        'store/product_detail.html',
        {'product': product}
    )


def cart_detail(request):
    cart = _get_cart(request)
    product_ids = [int(pid) for pid in cart.keys() if str(pid).isdigit()]
    products = Product.objects.filter(id__in=product_ids)
    product_map = {str(product.id): product for product in products}

    cart_items = []
    cart_subtotal = Decimal('0.00')
    cart_changed = False

    for pid, item_data in list(cart.items()):
        product = product_map.get(str(pid))
        if product is None or not isinstance(item_data, dict):
            del cart[pid]
            cart_changed = True
            continue

        qty = item_data.get('quantity', 0)
        if not isinstance(qty, int) or qty <= 0:
            del cart[pid]
            cart_changed = True
            continue

        if product.stock <= 0:
            del cart[pid]
            cart_changed = True
            messages.warning(
                request,
                f'{product.name} is currently out of stock and was removed from your cart.'
            )
            continue

        if qty > product.stock:
            qty = product.stock
            cart[pid]['quantity'] = qty
            cart_changed = True
            messages.warning(
                request,
                f'Quantity for {product.name} was adjusted to available stock ({product.stock}).'
            )

        subtotal = product.price * qty
        cart_subtotal += subtotal
        cart_items.append(
            {
                'product': product,
                'quantity': qty,
                'subtotal': subtotal,
            }
        )

    if cart_changed:
        _save_cart(request, cart)

    return render(
        request,
        'store/cart.html',
        {
            'cart_items': cart_items,
            'cart_subtotal': cart_subtotal,
        }
    )


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if product.stock <= 0:
        messages.error(request, f'{product.name} is currently out of stock.')
        return redirect('product_detail', product_id=product.id)

    try:
        quantity = int(request.POST.get('quantity', '1'))
    except (TypeError, ValueError):
        messages.error(request, 'Please enter a valid quantity.')
        return redirect('product_detail', product_id=product.id)

    if quantity <= 0:
        messages.error(request, 'Quantity must be at least 1.')
        return redirect('product_detail', product_id=product.id)

    cart = _get_cart(request)
    pid = str(product.id)
    existing_data = cart.get(pid)
    current_qty = 0
    if isinstance(existing_data, dict):
        raw_qty = existing_data.get('quantity', 0)
        if isinstance(raw_qty, int) and raw_qty > 0:
            current_qty = raw_qty

    new_qty = current_qty + quantity
    if new_qty > product.stock:
        if current_qty >= product.stock:
            messages.error(
                request,
                f'You already have the maximum available stock ({product.stock}) of {product.name} in your cart.'
            )
        else:
            messages.error(
                request,
                f'Only {product.stock} unit(s) of {product.name} are available in stock (you already have {current_qty} in your cart).'
            )
        return redirect('product_detail', product_id=product.id)

    cart[pid] = {'quantity': new_qty}
    _save_cart(request, cart)
    messages.success(request, f'Added {quantity} × {product.name} to your cart.')
    return redirect('cart_detail')


@require_POST
def update_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = _get_cart(request)
    pid = str(product.id)

    if pid not in cart or not isinstance(cart[pid], dict):
        messages.error(request, 'That item is not in your cart.')
        return redirect('cart_detail')

    current_qty = cart[pid].get('quantity', 1)
    if not isinstance(current_qty, int) or current_qty <= 0:
        current_qty = 1

    action = request.POST.get('action', '').strip().lower()

    if action == 'increase':
        new_qty = current_qty + 1
    elif action == 'decrease':
        if current_qty <= 1:
            messages.error(request, 'Quantity cannot be less than 1. Use Remove to delete the item.')
            return redirect('cart_detail')
        new_qty = current_qty - 1
    else:
        try:
            new_qty = int(request.POST.get('quantity', ''))
        except (TypeError, ValueError):
            messages.error(request, 'Please enter a valid quantity.')
            return redirect('cart_detail')

        if new_qty <= 0:
            messages.error(request, 'Quantity must be at least 1.')
            return redirect('cart_detail')

    if product.stock <= 0:
        del cart[pid]
        _save_cart(request, cart)
        messages.warning(
            request,
            f'{product.name} is currently out of stock and was removed from your cart.'
        )
        return redirect('cart_detail')

    if new_qty > product.stock:
        messages.error(
            request,
            f'Only {product.stock} unit(s) of {product.name} are available in stock.'
        )
        return redirect('cart_detail')

    cart[pid]['quantity'] = new_qty
    _save_cart(request, cart)
    messages.success(request, f'Updated {product.name} quantity to {new_qty}.')
    return redirect('cart_detail')


@require_POST
def remove_from_cart(request, product_id):
    cart = _get_cart(request)
    pid = str(product_id)

    if pid in cart:
        del cart[pid]
        _save_cart(request, cart)
        messages.success(request, 'Item removed from your cart.')

    return redirect('cart_detail')


def _get_safe_redirect_url(request, fallback='home'):
    next_url = request.POST.get('next') or request.GET.get('next', '')
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return fallback


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    next_url = request.POST.get('next') or request.GET.get('next', '')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            saved_cart = dict(_get_cart(request))
            user = form.save()
            login(request, user)
            if saved_cart:
                _save_cart(request, saved_cart)
            messages.success(
                request,
                f'Welcome to HAZINA, {user.username}! Your account has been created.'
            )
            return redirect(_get_safe_redirect_url(request))
    else:
        form = RegisterForm()

    return render(
        request,
        'store/register.html',
        {
            'form': form,
            'next': next_url,
        }
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    next_url = request.POST.get('next') or request.GET.get('next', '')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            saved_cart = dict(_get_cart(request))
            login(request, user)
            if saved_cart:
                _save_cart(request, saved_cart)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect(_get_safe_redirect_url(request))
    else:
        form = AuthenticationForm(request)

    return render(
        request,
        'store/login.html',
        {
            'form': form,
            'next': next_url,
        }
    )


@require_POST
def logout_view(request):
    saved_cart = dict(_get_cart(request))
    logout(request)
    if saved_cart:
        _save_cart(request, saved_cart)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')


class CheckoutValidationError(Exception):
    pass


def _build_checkout_summary(cart):
    product_ids = [int(pid) for pid in cart.keys() if str(pid).isdigit()]
    products = Product.objects.filter(id__in=product_ids).order_by('id')
    product_map = {str(product.id): product for product in products}

    items = []
    subtotal = Decimal('0.00')
    error_message = None

    for pid, item_data in cart.items():
        product = product_map.get(str(pid))
        if product is None or not isinstance(item_data, dict):
            error_message = 'One or more products in your cart are no longer available. Please review your cart.'
            break

        qty = item_data.get('quantity', 0)
        if not isinstance(qty, int) or qty <= 0:
            error_message = 'Your cart contains an invalid quantity. Please review your cart.'
            break

        if product.stock <= 0:
            error_message = f'{product.name} is currently out of stock. Please remove it from your cart before checking out.'
            break

        if qty > product.stock:
            error_message = f'Only {product.stock} unit(s) of {product.name} are available in stock. Please adjust your cart quantity.'
            break

        line_total = product.price * qty
        subtotal += line_total
        items.append(
            {
                'product': product,
                'quantity': qty,
                'unit_price': product.price,
                'subtotal': line_total,
            }
        )

    return items, subtotal, error_message


@login_required
def checkout_view(request):
    cart = _get_cart(request)
    if not cart:
        messages.warning(request, 'Your shopping cart is empty. Add items before proceeding to checkout.')
        return redirect('cart_detail')

    if request.method == 'POST':
        session_token = request.session.get('checkout_token')
        submitted_token = request.POST.get('checkout_token', '')
        if not session_token or not submitted_token or submitted_token != session_token:
            messages.error(
                request,
                'This order submission has already been processed or expired. Please review your cart.'
            )
            return redirect('cart_detail')

        form = CheckoutForm(request.POST)
        if not form.is_valid():
            items, subtotal, error_message = _build_checkout_summary(cart)
            if error_message:
                messages.error(request, error_message)
                return redirect('cart_detail')
            messages.error(
                request,
                'Please review and correct the highlighted delivery details below.'
            )
            return render(
                request,
                'store/checkout.html',
                {
                    'form': form,
                    'cart_items': items,
                    'cart_subtotal': subtotal,
                    'checkout_token': session_token,
                },
            )

        # Consume the one-time token before attempting order creation
        request.session.pop('checkout_token', None)
        request.session.modified = True

        try:
            with transaction.atomic():
                product_ids = sorted(int(pid) for pid in cart.keys() if str(pid).isdigit())
                if not product_ids:
                    raise CheckoutValidationError('Your shopping cart is empty.')

                qs = Product.objects.filter(id__in=product_ids).order_by('id')
                if connection.features.has_select_for_update:
                    qs = qs.select_for_update()
                product_map = {str(product.id): product for product in qs}

                validated_items = []
                total_amount = Decimal('0.00')

                for pid, item_data in cart.items():
                    product = product_map.get(str(pid))
                    if product is None or not isinstance(item_data, dict):
                        raise CheckoutValidationError(
                            'One or more products in your cart are no longer available.'
                        )

                    qty = item_data.get('quantity', 0)
                    if not isinstance(qty, int) or qty <= 0:
                        raise CheckoutValidationError(
                            'Your cart contains an invalid item quantity.'
                        )

                    if product.stock <= 0:
                        raise CheckoutValidationError(
                            f'{product.name} is currently out of stock.'
                        )

                    if qty > product.stock:
                        raise CheckoutValidationError(
                            f'Only {product.stock} unit(s) of {product.name} are available in stock.'
                        )

                    unit_price = product.price
                    line_total = unit_price * qty
                    total_amount += line_total
                    validated_items.append(
                        {
                            'product': product,
                            'product_name': product.name,
                            'unit_price': unit_price,
                            'quantity': qty,
                            'line_total': line_total,
                        }
                    )

                if not validated_items:
                    raise CheckoutValidationError('Your shopping cart is empty.')

                order = Order.objects.create(
                    user=request.user,
                    full_name=form.cleaned_data['full_name'],
                    phone=form.cleaned_data['phone'],
                    address=form.cleaned_data['address'],
                    city=form.cleaned_data['city'],
                    state=form.cleaned_data['state'],
                    pin_code=form.cleaned_data['pin_code'],
                    total_amount=total_amount,
                    status='confirmed',
                    payment_status='simulated_paid',
                )

                for item in validated_items:
                    updated_rows = Product.objects.filter(
                        id=item['product'].id,
                        stock__gte=item['quantity'],
                    ).update(stock=F('stock') - item['quantity'])
                    if updated_rows != 1:
                        raise CheckoutValidationError(
                            f'Insufficient stock for {item["product_name"]}. Please review your cart.'
                        )

                    OrderItem.objects.create(
                        order=order,
                        product=item['product'],
                        product_name=item['product_name'],
                        unit_price=item['unit_price'],
                        quantity=item['quantity'],
                        line_total=item['line_total'],
                    )
        except CheckoutValidationError as exc:
            messages.error(request, str(exc))
            return redirect('cart_detail')

        request.session.pop(CART_SESSION_KEY, None)
        request.session.modified = True
        messages.success(request, f'Order {order.order_number} confirmed! Thank you for shopping with HAZINA.')
        return redirect('order_confirmation', order_number=order.order_number)

    items, subtotal, error_message = _build_checkout_summary(cart)
    if error_message or not items:
        messages.error(request, error_message or 'Your shopping cart is empty.')
        return redirect('cart_detail')

    checkout_token = uuid.uuid4().hex
    request.session['checkout_token'] = checkout_token
    request.session.modified = True

    initial_data = {}
    full_name = request.user.get_full_name().strip()
    if full_name:
        initial_data['full_name'] = full_name

    form = CheckoutForm(initial=initial_data)

    return render(
        request,
        'store/checkout.html',
        {
            'form': form,
            'cart_items': items,
            'cart_subtotal': subtotal,
            'checkout_token': checkout_token,
        },
    )


@login_required
def order_confirmation(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        order_number=order_number,
        user=request.user,
    )
    return render(
        request,
        'store/order_confirmation.html',
        {'order': order},
    )


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product')
    return render(
        request,
        'store/order_history.html',
        {'orders': orders},
    )


@login_required
def profile_view(request):
    order_count = request.user.orders.count()
    return render(
        request,
        'store/profile.html',
        {
            'profile_user': request.user,
            'order_count': order_count,
        },
    )
