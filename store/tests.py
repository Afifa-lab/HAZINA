from decimal import Decimal

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .models import Order, OrderItem, Product


class AuthFeatureTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.product = Product.objects.create(
            name='Silk Scarf',
            description='Elegant burgundy silk scarf.',
            price=Decimal('999.00'),
            category='accessories',
            stock=10,
            is_featured=True,
        )

    def test_successful_registration_auto_login_and_cart_preserved(self):
        self.client.post(reverse('add_to_cart', args=[self.product.id]), {'quantity': '2'})
        self.assertEqual(self.client.session.get('cart'), {str(self.product.id): {'quantity': 2}})

        resp = self.client.post(
            reverse('register'),
            {
                'username': 'ananya_k',
                'email': 'Ananya@Example.com',
                'password1': 'HazinaTreasure99!',
                'password2': 'HazinaTreasure99!',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertRedirects(resp, reverse('home'))
        self.assertTrue(resp.context['user'].is_authenticated)
        self.assertEqual(resp.context['user'].username, 'ananya_k')
        self.assertEqual(User.objects.get(username='ananya_k').email, 'ananya@example.com')
        self.assertEqual(self.client.session.get('cart'), {str(self.product.id): {'quantity': 2}})
        self.assertContains(resp, 'Cart (2)')
        self.assertContains(resp, reverse('profile'))
        self.assertContains(resp, 'My Profile (ananya_k)')
        self.assertContains(resp, '>A</a>')

    def test_duplicate_username_and_case_insensitive_email_rejected(self):
        User.objects.create_user(
            username='existing_user',
            email='buyer@example.com',
            password='HazinaTreasure99!',
        )

        resp_user = self.client.post(
            reverse('register'),
            {
                'username': 'existing_user',
                'email': 'other@example.com',
                'password1': 'HazinaTreasure99!',
                'password2': 'HazinaTreasure99!',
            },
        )
        self.assertEqual(resp_user.status_code, 200)
        self.assertTrue(resp_user.context['form'].errors.get('username'))

        resp_email = self.client.post(
            reverse('register'),
            {
                'username': 'brand_new_user',
                'email': 'BUYER@EXAMPLE.COM',
                'password1': 'HazinaTreasure99!',
                'password2': 'HazinaTreasure99!',
            },
        )
        self.assertEqual(resp_email.status_code, 200)
        self.assertTrue(resp_email.context['form'].errors.get('email'))

    def test_password_validation_enforced(self):
        resp_weak = self.client.post(
            reverse('register'),
            {
                'username': 'weakpass_user',
                'email': 'weak@example.com',
                'password1': '123456',
                'password2': '123456',
            },
        )
        self.assertEqual(resp_weak.status_code, 200)
        self.assertTrue(resp_weak.context['form'].errors.get('password2'))
        self.assertFalse(User.objects.filter(username='weakpass_user').exists())

        resp_mismatch = self.client.post(
            reverse('register'),
            {
                'username': 'mismatch_user',
                'email': 'mismatch@example.com',
                'password1': 'HazinaTreasure99!',
                'password2': 'DifferentPass99!',
            },
        )
        self.assertEqual(resp_mismatch.status_code, 200)
        self.assertTrue(resp_mismatch.context['form'].errors.get('password2'))

    def test_login_success_failure_and_cart_preservation(self):
        User.objects.create_user(
            username='rohan_m',
            email='rohan@example.com',
            password='HazinaTreasure99!',
        )

        resp_bad = self.client.post(
            reverse('login'),
            {'username': 'rohan_m', 'password': 'WrongPassword'},
        )
        self.assertEqual(resp_bad.status_code, 200)
        self.assertFalse(resp_bad.context['user'].is_authenticated)
        self.assertTrue(resp_bad.context['form'].non_field_errors())

        self.client.post(reverse('add_to_cart', args=[self.product.id]), {'quantity': '3'})
        resp_ok = self.client.post(
            reverse('login'),
            {'username': 'rohan_m', 'password': 'HazinaTreasure99!'},
            follow=True,
        )
        self.assertRedirects(resp_ok, reverse('home'))
        self.assertTrue(resp_ok.context['user'].is_authenticated)
        self.assertEqual(self.client.session.get('cart'), {str(self.product.id): {'quantity': 3}})
        self.assertContains(resp_ok, 'Cart (3)')
        self.assertContains(resp_ok, reverse('profile'))
        self.assertContains(resp_ok, 'My Profile (rohan_m)')
        self.assertContains(resp_ok, '>R</a>')

    def test_logout_get_rejected_and_post_preserves_cart(self):
        User.objects.create_user(
            username='meera_s',
            email='meera@example.com',
            password='HazinaTreasure99!',
        )
        self.client.post(reverse('add_to_cart', args=[self.product.id]), {'quantity': '2'})
        self.client.post(reverse('login'), {'username': 'meera_s', 'password': 'HazinaTreasure99!'})

        resp_get = self.client.get(reverse('logout'))
        self.assertEqual(resp_get.status_code, 405)
        self.assertTrue(self.client.session.get('_auth_user_id'))

        resp_post = self.client.post(reverse('logout'), follow=True)
        self.assertRedirects(resp_post, reverse('home'))
        self.assertFalse(resp_post.context['user'].is_authenticated)
        self.assertEqual(self.client.session.get('cart'), {str(self.product.id): {'quantity': 2}})
        self.assertContains(resp_post, 'You have been logged out successfully.')
        self.assertContains(resp_post, 'Cart (2)')

    def test_safe_next_redirect_handling(self):
        User.objects.create_user(
            username='kavya_r',
            email='kavya@example.com',
            password='HazinaTreasure99!',
        )

        resp_local = self.client.post(
            reverse('login'),
            {
                'username': 'kavya_r',
                'password': 'HazinaTreasure99!',
                'next': reverse('cart_detail'),
            },
        )
        self.assertRedirects(resp_local, reverse('cart_detail'))

        self.client.post(reverse('logout'))

        resp_evil = self.client.post(
            reverse('login'),
            {
                'username': 'kavya_r',
                'password': 'HazinaTreasure99!',
                'next': 'https://evil.example/phish',
            },
        )
        self.assertRedirects(resp_evil, reverse('home'))


class CatalogueAndEdgeCaseTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.featured_fashion = Product.objects.create(
            name='Ivory Tunic',
            description='Breathable cotton tunic.',
            price=Decimal('1299.00'),
            category='fashion',
            stock=8,
            is_featured=True,
        )
        self.tech_item = Product.objects.create(
            name='Studio Earbuds',
            description='Minimal wireless audio.',
            price=Decimal('2499.00'),
            category='technology',
            stock=4,
            is_featured=False,
        )
        self.out_of_stock_item = Product.objects.create(
            name='Brass Candle Holder',
            description='Handcrafted lifestyle accent.',
            price=Decimal('899.00'),
            category='lifestyle',
            stock=0,
            is_featured=False,
        )

    def test_homepage_shows_only_featured_and_catalogue_filters_categories(self):
        home_resp = self.client.get(reverse('home'))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, 'Ivory Tunic')
        self.assertNotContains(home_resp, 'Studio Earbuds')

        all_resp = self.client.get(reverse('product_list'))
        self.assertEqual(all_resp.status_code, 200)
        self.assertContains(all_resp, 'Shop All Products')
        self.assertContains(all_resp, 'Ivory Tunic')
        self.assertContains(all_resp, 'Studio Earbuds')
        self.assertContains(all_resp, 'Brass Candle Holder')

        tech_resp = self.client.get(reverse('product_list'), {'category': 'technology'})
        self.assertEqual(tech_resp.status_code, 200)
        self.assertContains(tech_resp, 'Studio Earbuds')
        self.assertNotContains(tech_resp, 'Ivory Tunic')

        invalid_resp = self.client.get(reverse('product_list'), {'category': 'unknown'})
        self.assertEqual(invalid_resp.status_code, 200)
        self.assertContains(invalid_resp, 'Shop All Products')
        self.assertContains(invalid_resp, 'Ivory Tunic')
        self.assertContains(invalid_resp, 'Studio Earbuds')

    def test_empty_category_and_empty_catalogue_states(self):
        empty_cat_resp = self.client.get(reverse('product_list'), {'category': 'accessories'})
        self.assertEqual(empty_cat_resp.status_code, 200)
        self.assertContains(empty_cat_resp, 'No products found in Accessories right now.')
        self.assertContains(empty_cat_resp, 'View All Products')

        Product.objects.all().delete()

        empty_all_resp = self.client.get(reverse('product_list'))
        self.assertEqual(empty_all_resp.status_code, 200)
        self.assertContains(empty_all_resp, 'No products available yet.')

        empty_home_resp = self.client.get(reverse('home'))
        self.assertEqual(empty_home_resp.status_code, 200)
        self.assertContains(empty_home_resp, 'No featured products available yet.')

    def test_missing_product_image_fallback_renders_gracefully(self):
        home_resp = self.client.get(reverse('home'))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, 'class="product-art"')

        list_resp = self.client.get(reverse('product_list'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'class="product-art"')

        detail_resp = self.client.get(reverse('product_detail', args=[self.featured_fashion.id]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Image Unavailable')

        self.client.post(reverse('add_to_cart', args=[self.featured_fashion.id]), {'quantity': '1'})
        cart_resp = self.client.get(reverse('cart_detail'))
        self.assertEqual(cart_resp.status_code, 200)
        self.assertContains(cart_resp, 'class="cart-item-art"')

    def test_out_of_stock_product_ui_and_server_rejection(self):
        detail_resp = self.client.get(reverse('product_detail', args=[self.out_of_stock_item.id]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Out of Stock')
        self.assertNotContains(detail_resp, reverse('add_to_cart', args=[self.out_of_stock_item.id]))

        add_resp = self.client.post(
            reverse('add_to_cart', args=[self.out_of_stock_item.id]),
            {'quantity': '1'},
            follow=True,
        )
        self.assertRedirects(add_resp, reverse('product_detail', args=[self.out_of_stock_item.id]))
        self.assertContains(add_resp, 'currently out of stock')
        self.assertFalse(self.client.session.get('cart'))

        # If a product goes out of stock while already in a session cart, cart_detail removes it
        self.client.post(reverse('add_to_cart', args=[self.tech_item.id]), {'quantity': '1'})
        Product.objects.filter(id=self.tech_item.id).update(stock=0)
        cart_resp = self.client.get(reverse('cart_detail'))
        self.assertEqual(cart_resp.status_code, 200)
        self.assertContains(cart_resp, 'currently out of stock and was removed from your cart')
        self.assertEqual(self.client.session.get('cart'), {})

    def test_invalid_product_url_returns_404(self):
        resp = self.client.get(reverse('product_detail', args=[99999]))
        self.assertEqual(resp.status_code, 404)


class CartTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.product1 = Product.objects.create(
            name='Classic Everyday Tote',
            description='Canvas everyday tote.',
            price=Decimal('899.00'),
            category='accessories',
            stock=10,
            is_featured=True,
        )
        self.product2 = Product.objects.create(
            name='Essential Cotton Shirt',
            description='Soft everyday shirt.',
            price=Decimal('1299.50'),
            category='fashion',
            stock=6,
            is_featured=True,
        )

    def test_empty_cart_display_and_nav_count(self):
        resp = self.client.get(reverse('cart_detail'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Your shopping cart is currently empty')
        self.assertContains(resp, 'Cart (0)')

    def test_add_to_cart_merges_duplicate_entries_and_persists_across_pages(self):
        resp1 = self.client.post(
            reverse('add_to_cart', args=[self.product1.id]),
            {'quantity': '2'},
            follow=True,
        )
        self.assertRedirects(resp1, reverse('cart_detail'))
        self.assertContains(resp1, 'Cart (2)')
        self.assertContains(resp1, '1798.00')

        resp2 = self.client.post(
            reverse('add_to_cart', args=[self.product1.id]),
            {'quantity': '1'},
            follow=True,
        )
        self.assertRedirects(resp2, reverse('cart_detail'))
        self.assertEqual(self.client.session.get('cart'), {str(self.product1.id): {'quantity': 3}})
        self.assertEqual(len(resp2.context['cart_items']), 1)
        self.assertEqual(resp2.context['cart_subtotal'], Decimal('2697.00'))

        home_resp = self.client.get(reverse('home'))
        self.assertContains(home_resp, 'Cart (3)')
        cat_resp = self.client.get(reverse('product_list'))
        self.assertContains(cat_resp, 'Cart (3)')

    def test_update_cart_increase_decrease_and_min_quantity_guard(self):
        self.client.post(reverse('add_to_cart', args=[self.product1.id]), {'quantity': '1'})

        inc_resp = self.client.post(
            reverse('update_cart', args=[self.product1.id]),
            {'action': 'increase'},
            follow=True,
        )
        self.assertEqual(self.client.session.get('cart')[str(self.product1.id)]['quantity'], 2)
        self.assertContains(inc_resp, 'Cart (2)')

        dec_resp = self.client.post(
            reverse('update_cart', args=[self.product1.id]),
            {'action': 'decrease'},
            follow=True,
        )
        self.assertEqual(self.client.session.get('cart')[str(self.product1.id)]['quantity'], 1)
        self.assertContains(dec_resp, 'Cart (1)')

        # Decreasing at quantity 1 is blocked
        min_resp = self.client.post(
            reverse('update_cart', args=[self.product1.id]),
            {'action': 'decrease'},
            follow=True,
        )
        self.assertEqual(self.client.session.get('cart')[str(self.product1.id)]['quantity'], 1)
        self.assertContains(min_resp, 'Quantity cannot be less than 1')

    def test_add_and_update_reject_zero_negative_invalid_and_overstock_quantities(self):
        for bad_qty in ('0', '-2', 'abc', '99'):
            resp = self.client.post(
                reverse('add_to_cart', args=[self.product1.id]),
                {'quantity': bad_qty},
                follow=True,
            )
            self.assertRedirects(resp, reverse('product_detail', args=[self.product1.id]))
            self.assertFalse(self.client.session.get('cart'))

        self.client.post(reverse('add_to_cart', args=[self.product1.id]), {'quantity': '2'})

        for bad_qty in ('0', '-1', 'xyz', '11'):
            resp = self.client.post(
                reverse('update_cart', args=[self.product1.id]),
                {'quantity': bad_qty},
                follow=True,
            )
            self.assertRedirects(resp, reverse('cart_detail'))
            self.assertEqual(self.client.session.get('cart')[str(self.product1.id)]['quantity'], 2)

    def test_multi_product_decimal_subtotal_and_remove_from_cart(self):
        self.client.post(reverse('add_to_cart', args=[self.product1.id]), {'quantity': '2'})
        resp_multi = self.client.post(
            reverse('add_to_cart', args=[self.product2.id]),
            {'quantity': '2'},
            follow=True,
        )
        expected_total = (Decimal('899.00') * 2) + (Decimal('1299.50') * 2)
        self.assertEqual(resp_multi.context['cart_subtotal'], expected_total)
        self.assertContains(resp_multi, '4397.00')
        self.assertContains(resp_multi, 'Cart (4)')

        self.client.post(reverse('remove_from_cart', args=[self.product1.id]))
        self.assertNotIn(str(self.product1.id), self.client.session.get('cart', {}))

        resp_empty = self.client.post(
            reverse('remove_from_cart', args=[self.product2.id]),
            follow=True,
        )
        self.assertContains(resp_empty, 'Your shopping cart is currently empty')
        self.assertContains(resp_empty, 'Cart (0)')


class CheckoutAndOrderTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user_a = User.objects.create_user(
            username='buyer_a',
            email='buyera@example.com',
            password='HazinaTreasure99!',
        )
        self.user_b = User.objects.create_user(
            username='buyer_b',
            email='buyerb@example.com',
            password='HazinaTreasure99!',
        )
        self.product1 = Product.objects.create(
            name='Burgundy Linen Shirt',
            description='Classic tailored shirt.',
            price=Decimal('1499.00'),
            category='fashion',
            stock=5,
            is_featured=True,
        )
        self.product2 = Product.objects.create(
            name='Ceramic Mug',
            description='Matte ivory ceramic mug.',
            price=Decimal('499.50'),
            category='lifestyle',
            stock=3,
            is_featured=False,
        )

    def _valid_delivery_data(self, token):
        return {
            'checkout_token': token,
            'full_name': 'Aarav Sharma',
            'phone': '9876543210',
            'address': '42 MG Road, Indiranagar',
            'city': 'Bengaluru',
            'state': 'Karnataka',
            'pin_code': '560038',
        }

    def test_unauthenticated_access_redirects_to_login_and_preserves_cart(self):
        resp_checkout = self.client.get(reverse('checkout'))
        self.assertRedirects(resp_checkout, f"{reverse('login')}?next={reverse('checkout')}")

        resp_orders = self.client.get(reverse('order_history'))
        self.assertRedirects(resp_orders, f"{reverse('login')}?next={reverse('order_history')}")

        self.client.post(reverse('add_to_cart', args=[self.product1.id]), {'quantity': '2'})
        resp_login = self.client.post(
            reverse('login'),
            {
                'username': 'buyer_a',
                'password': 'HazinaTreasure99!',
                'next': reverse('checkout'),
            },
            follow=True,
        )
        self.assertRedirects(resp_login, reverse('checkout'))
        self.assertContains(resp_login, 'Burgundy Linen Shirt')
        self.assertContains(resp_login, '2998.00')

    def test_empty_cart_redirects_from_checkout(self):
        self.client.force_login(self.user_a)
        resp_get = self.client.get(reverse('checkout'), follow=True)
        self.assertRedirects(resp_get, reverse('cart_detail'))
        self.assertContains(resp_get, 'empty')

        resp_post = self.client.post(reverse('checkout'), {}, follow=True)
        self.assertRedirects(resp_post, reverse('cart_detail'))

    def test_invalid_form_preserves_cart_stock_and_allows_retry(self):
        self.client.force_login(self.user_a)
        self.client.post(reverse('add_to_cart', args=[self.product1.id]), {'quantity': '2'})
        get_resp = self.client.get(reverse('checkout'))
        token = get_resp.context['checkout_token']

        bad_data = self._valid_delivery_data(token)
        bad_data['pin_code'] = '12AB'
        bad_data['phone'] = '123'
        resp_bad = self.client.post(reverse('checkout'), bad_data)
        self.assertEqual(resp_bad.status_code, 200)
        self.assertTrue(resp_bad.context['form'].errors.get('pin_code'))
        self.assertTrue(resp_bad.context['form'].errors.get('phone'))
        self.assertEqual(Order.objects.count(), 0)
        self.product1.refresh_from_db()
        self.assertEqual(self.product1.stock, 5)
        self.assertEqual(self.client.session.get('cart'), {str(self.product1.id): {'quantity': 2}})

        good_data = self._valid_delivery_data(resp_bad.context['checkout_token'])
        resp_ok = self.client.post(reverse('checkout'), good_data, follow=True)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(resp_ok.status_code, 200)

    def test_phone_and_pin_normalization_and_validation_display(self):
        self.client.force_login(self.user_a)
        self.client.post(reverse('add_to_cart', args=[self.product1.id]), {'quantity': '1'})

        token = self.client.get(reverse('checkout')).context['checkout_token']
        for bad_phone, bad_pin in [
            ('12345', '560038'),
            ('+1234567890123456', '560038'),
            ('98765abc10', '560038'),
            ('987/654/3210', '560038'),
            ('9876543210', '56003'),
            ('9876543210', '5600389'),
            ('9876543210', '56003A'),
        ]:
            payload = self._valid_delivery_data(token)
            payload['phone'] = bad_phone
            payload['pin_code'] = bad_pin
            resp_err = self.client.post(reverse('checkout'), payload)
            self.assertEqual(resp_err.status_code, 200)
            self.assertContains(resp_err, 'Please review and correct the highlighted delivery details below.')
            self.assertContains(resp_err, 'class="form-error-summary"')
            self.assertContains(resp_err, 'has-error')
            self.assertContains(resp_err, 'class="field-errors"')
            self.assertEqual(Order.objects.count(), 0)
            self.product1.refresh_from_db()
            self.assertEqual(self.product1.stock, 5)
            self.assertEqual(self.client.session.get('cart'), {str(self.product1.id): {'quantity': 1}})
            token = resp_err.context['checkout_token']

        payload_normal = self._valid_delivery_data(token)
        payload_normal['phone'] = '9876543210'
        payload_normal['pin_code'] = '560038'
        self.client.post(reverse('checkout'), payload_normal, follow=True)
        self.assertEqual(Order.objects.count(), 1)
        order1 = Order.objects.first()
        self.assertEqual(order1.phone, '9876543210')
        self.assertEqual(order1.pin_code, '560038')
        self.assertLessEqual(len(order1.phone), 15)

        self.client.post(reverse('add_to_cart', args=[self.product2.id]), {'quantity': '1'})
        token2 = self.client.get(reverse('checkout')).context['checkout_token']
        payload_fmt = self._valid_delivery_data(token2)
        payload_fmt['phone'] = '+91 (987) 654-32.10'
        payload_fmt['pin_code'] = ' 560 038 '
        resp_fmt = self.client.post(reverse('checkout'), payload_fmt, follow=True)
        self.assertEqual(Order.objects.count(), 2)
        order2 = Order.objects.first()
        self.assertEqual(order2.phone, '919876543210')
        self.assertEqual(order2.pin_code, '560038')
        self.assertLessEqual(len(order2.phone), 15)
        self.assertContains(resp_fmt, order2.order_number)

    def test_ignores_tampered_browser_prices_creates_snapshots_and_decrements_stock(self):
        self.client.force_login(self.user_a)
        self.client.post(reverse('add_to_cart', args=[self.product1.id]), {'quantity': '2'})
        self.client.post(reverse('add_to_cart', args=[self.product2.id]), {'quantity': '1'})

        get_resp = self.client.get(reverse('checkout'))
        token = get_resp.context['checkout_token']

        payload = self._valid_delivery_data(token)
        payload['total_amount'] = '1.00'
        payload['unit_price'] = '0.01'
        payload['price'] = '0.00'

        resp = self.client.post(reverse('checkout'), payload, follow=True)
        self.assertEqual(Order.objects.count(), 1)
        order = Order.objects.first()

        expected_total = (Decimal('1499.00') * 2) + Decimal('499.50')
        self.assertEqual(order.total_amount, expected_total)
        self.assertEqual(order.user, self.user_a)
        self.assertEqual(order.status, 'confirmed')
        self.assertEqual(order.payment_status, 'simulated_paid')
        self.assertRedirects(resp, reverse('order_confirmation', args=[order.order_number]))
        self.assertContains(resp, order.order_number)
        self.assertContains(resp, '3497.50')

        self.product1.refresh_from_db()
        self.product2.refresh_from_db()
        self.assertEqual(self.product1.stock, 3)
        self.assertEqual(self.product2.stock, 2)
        self.assertEqual(self.client.session.get('cart'), None)

        self.product1.name = 'Renamed Shirt'
        self.product1.price = Decimal('9999.00')
        self.product1.save()
        item1 = order.items.get(product=self.product1)
        self.assertEqual(item1.product_name, 'Burgundy Linen Shirt')
        self.assertEqual(item1.unit_price, Decimal('1499.00'))
        self.assertEqual(item1.line_total, Decimal('2998.00'))

    def test_atomic_rollback_on_insufficient_stock_preserves_cart_and_all_stock(self):
        self.client.force_login(self.user_a)
        self.client.post(reverse('add_to_cart', args=[self.product1.id]), {'quantity': '2'})
        self.client.post(reverse('add_to_cart', args=[self.product2.id]), {'quantity': '3'})

        get_resp = self.client.get(reverse('checkout'))
        token = get_resp.context['checkout_token']

        Product.objects.filter(id=self.product2.id).update(stock=1)

        resp = self.client.post(reverse('checkout'), self._valid_delivery_data(token), follow=True)
        self.assertRedirects(resp, reverse('cart_detail'))
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)

        self.product1.refresh_from_db()
        self.product2.refresh_from_db()
        self.assertEqual(self.product1.stock, 5)
        self.assertEqual(self.product2.stock, 1)
        self.assertIn(str(self.product1.id), self.client.session.get('cart', {}))

    def test_duplicate_submission_prevented(self):
        self.client.force_login(self.user_a)
        self.client.post(reverse('add_to_cart', args=[self.product1.id]), {'quantity': '1'})
        get_resp = self.client.get(reverse('checkout'))
        token = get_resp.context['checkout_token']

        self.client.post(reverse('checkout'), self._valid_delivery_data(token), follow=True)
        self.assertEqual(Order.objects.count(), 1)
        self.product1.refresh_from_db()
        self.assertEqual(self.product1.stock, 4)

        self.client.post(reverse('add_to_cart', args=[self.product1.id]), {'quantity': '1'})
        resp2 = self.client.post(reverse('checkout'), self._valid_delivery_data(token), follow=True)
        self.assertRedirects(resp2, reverse('cart_detail'))
        self.assertContains(resp2, 'already been processed or expired')
        self.assertEqual(Order.objects.count(), 1)
        self.product1.refresh_from_db()
        self.assertEqual(self.product1.stock, 4)

    def test_order_confirmation_owner_only_and_order_history(self):
        self.client.force_login(self.user_a)
        self.client.post(reverse('add_to_cart', args=[self.product1.id]), {'quantity': '1'})
        token = self.client.get(reverse('checkout')).context['checkout_token']
        self.client.post(reverse('checkout'), self._valid_delivery_data(token))
        order_a = Order.objects.get(user=self.user_a)

        hist_a = self.client.get(reverse('order_history'))
        self.assertEqual(hist_a.status_code, 200)
        self.assertContains(hist_a, order_a.order_number)

        self.client.force_login(self.user_b)
        conf_b = self.client.get(reverse('order_confirmation', args=[order_a.order_number]))
        self.assertEqual(conf_b.status_code, 404)

        hist_b = self.client.get(reverse('order_history'))
        self.assertEqual(hist_b.status_code, 200)
        self.assertNotContains(hist_b, order_a.order_number)
        self.assertContains(hist_b, "haven't placed any orders yet")


class SecurityAndEndpointMethodTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='sec_user',
            email='sec@example.com',
            password='HazinaTreasure99!',
        )
        self.product = Product.objects.create(
            name='Leather Cardholder',
            description='Compact burgundy wallet.',
            price=Decimal('799.00'),
            category='accessories',
            stock=5,
            is_featured=False,
        )

    def test_csrf_enforced_rejects_posts_without_token(self):
        csrf_client = Client(enforce_csrf_checks=True)

        # Fetch login page to obtain CSRF cookie, then POST without csrfmiddlewaretoken
        csrf_client.get(reverse('login'))
        resp_login = csrf_client.post(
            reverse('login'),
            {'username': 'sec_user', 'password': 'HazinaTreasure99!'},
        )
        self.assertEqual(resp_login.status_code, 403)
        self.assertIn(b'CSRF', resp_login.content)

        csrf_client.get(reverse('register'))
        resp_register = csrf_client.post(
            reverse('register'),
            {
                'username': 'new_csrf_user',
                'email': 'newcsrf@example.com',
                'password1': 'HazinaTreasure99!',
                'password2': 'HazinaTreasure99!',
            },
        )
        self.assertEqual(resp_register.status_code, 403)
        self.assertIn(b'CSRF', resp_register.content)
        self.assertFalse(User.objects.filter(username='new_csrf_user').exists())

        csrf_client.get(reverse('product_detail', args=[self.product.id]))
        resp_cart = csrf_client.post(
            reverse('add_to_cart', args=[self.product.id]),
            {'quantity': '1'},
        )
        self.assertEqual(resp_cart.status_code, 403)
        self.assertIn(b'CSRF', resp_cart.content)

        # Authenticated checkout POST with cart + checkout_token in session, missing CSRF token
        csrf_client.force_login(self.user)
        session = csrf_client.session
        session['cart'] = {str(self.product.id): {'quantity': 1}}
        session.save()
        get_checkout = csrf_client.get(reverse('checkout'))
        checkout_token = get_checkout.context['checkout_token']

        resp_checkout = csrf_client.post(
            reverse('checkout'),
            {
                'checkout_token': checkout_token,
                'full_name': 'Sec User',
                'phone': '9876543210',
                'address': '101 Main Street',
                'city': 'Pune',
                'state': 'Maharashtra',
                'pin_code': '411001',
            },
        )
        self.assertEqual(resp_checkout.status_code, 403)
        self.assertIn(b'CSRF', resp_checkout.content)
        self.assertEqual(Order.objects.count(), 0)

    def test_get_rejected_on_post_only_cart_endpoints(self):
        client = Client()
        for url in (
            reverse('add_to_cart', args=[self.product.id]),
            reverse('update_cart', args=[self.product.id]),
            reverse('remove_from_cart', args=[self.product.id]),
        ):
            resp = client.get(url)
            self.assertEqual(resp.status_code, 405)


class ProfileTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user_sarah = User.objects.create_user(
            username='Sarah',
            email='sarah@example.com',
            password='HazinaTreasure99!',
        )
        self.user_other = User.objects.create_user(
            username='other_buyer',
            email='other@example.com',
            password='HazinaTreasure99!',
            first_name='Maya',
            last_name='Verma',
        )
        Order.objects.create(
            user=self.user_sarah,
            full_name='Sarah Khan',
            phone='9876543210',
            address='12 Rose Lane',
            city='Mumbai',
            state='Maharashtra',
            pin_code='400001',
            total_amount=Decimal('1499.00'),
        )

    def test_unauthenticated_profile_redirects_to_login_and_returns_after_login(self):
        resp_guest = self.client.get(reverse('profile'))
        self.assertRedirects(resp_guest, f"{reverse('login')}?next={reverse('profile')}")

        resp_login = self.client.post(
            reverse('login'),
            {
                'username': 'Sarah',
                'password': 'HazinaTreasure99!',
                'next': reverse('profile'),
            },
            follow=True,
        )
        self.assertRedirects(resp_login, reverse('profile'))
        self.assertContains(resp_login, 'My Profile')
        self.assertContains(resp_login, 'sarah@example.com')

    def test_profile_displays_own_account_info_order_link_and_initial_icon(self):
        self.client.force_login(self.user_sarah)
        resp = self.client.get(reverse('profile'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Sarah')
        self.assertContains(resp, 'sarah@example.com')
        self.assertContains(resp, 'Not provided')
        self.assertContains(resp, reverse('order_history'))
        self.assertContains(resp, 'View Order History')
        self.assertContains(resp, '>S</a>')
        self.assertEqual(resp.context['order_count'], 1)
        self.assertNotContains(resp, 'other@example.com')
        self.assertNotContains(resp, 'Maya Verma')

    def test_profile_isolated_per_user_and_no_id_parameter_route(self):
        self.client.force_login(self.user_other)
        resp = self.client.get(reverse('profile'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Maya Verma')
        self.assertContains(resp, 'other@example.com')
        self.assertContains(resp, '>M</a>')
        self.assertEqual(resp.context['order_count'], 0)
        self.assertNotContains(resp, 'sarah@example.com')

        # Attempting to access another user's profile via ID in URL is not routed (404)
        resp_id = self.client.get(f'/profile/{self.user_sarah.id}/')
        self.assertEqual(resp_id.status_code, 404)

    def test_navigation_profile_icon_for_authenticated_and_guest_nav_preserved(self):
        # Guest sees Login and Register, not profile icon link
        guest_home = self.client.get(reverse('home'))
        self.assertContains(guest_home, reverse('login'))
        self.assertContains(guest_home, reverse('register'))
        self.assertNotContains(guest_home, 'class="nav-profile-icon"')
        self.assertNotContains(guest_home, reverse('profile'))

        # Authenticated user sees profile icon, Orders, and Logout across pages
        self.client.force_login(self.user_sarah)
        for url_name in ('home', 'product_list', 'cart_detail'):
            page = self.client.get(reverse(url_name))
            self.assertEqual(page.status_code, 200)
            self.assertContains(page, reverse('profile'))
            self.assertContains(page, 'My Profile (Sarah)')
            self.assertContains(page, '>S</a>')
            self.assertContains(page, reverse('order_history'))
            self.assertContains(page, reverse('logout'))
