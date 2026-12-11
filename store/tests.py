from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from .models import Cart, CartItem, Category, Order, OrderItem, Product


class StoreFlowTests(TestCase):
    ajax_headers = {
        'X-Requested-With': 'XMLHttpRequest',
        'Accept': 'application/json',
    }

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='shopper',
            email='shopper@example.com',
            password='BrightPine!4829',
        )
        self.category = Category.objects.create(name='Home')
        self.product = Product.objects.create(
            category=self.category,
            name='Ceramic mug',
            description='A sturdy everyday mug.',
            price=Decimal('12.50'),
            stock=5,
        )
        self.client.force_login(self.user)

    def test_home_lists_active_products_and_categories(self):
        response = self.client.get(reverse('store:home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ceramic mug')
        self.assertContains(response, 'Home')
        self.assertContains(response, 'Add to cart')

    def test_add_to_cart_combines_duplicate_product(self):
        url = reverse('store:add_to_cart', args=(self.product.pk,))

        self.client.post(url, {'quantity': 2})
        self.client.post(url, {'quantity': 1})

        cart = Cart.objects.get(user=self.user)
        self.assertEqual(cart.items.count(), 1)
        self.assertEqual(cart.items.get().quantity, 3)

    def test_add_to_cart_does_not_create_item_when_stock_is_insufficient(self):
        self.product.stock = 0
        self.product.save(update_fields=('stock',))

        self.client.post(
            reverse('store:add_to_cart', args=(self.product.pk,)),
            {'quantity': 1},
        )

        self.assertFalse(CartItem.objects.exists())

    def test_guest_add_to_cart_returns_to_product_after_login(self):
        self.client.logout()
        response = self.client.post(
            reverse('store:add_to_cart', args=(self.product.pk,)),
            {'quantity': 1},
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn('next=/products/', response.url)

    def test_checkout_saves_snapshots_reduces_stock_and_clears_cart(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)

        response = self.client.post(
            reverse('store:checkout'),
            {
                'full_name': 'Sample Shopper',
                'phone': '555-0101',
                'address': '42 Market Street',
            },
        )

        order = Order.objects.get(user=self.user)
        order_item = order.items.get()
        self.product.refresh_from_db()
        self.assertRedirects(response, reverse('store:order_detail', args=(order.pk,)))
        self.assertEqual(order.total_amount, Decimal('25.00'))
        self.assertEqual(order_item.product_name, 'Ceramic mug')
        self.assertEqual(order_item.price, Decimal('12.50'))
        self.assertEqual(order_item.quantity, 2)
        self.assertEqual(self.product.stock, 3)
        self.assertFalse(cart.items.exists())

        self.product.price = Decimal('15.00')
        self.product.save(update_fields=('price',))
        order_item.refresh_from_db()
        self.assertEqual(order_item.price, Decimal('12.50'))

    def test_checkout_rejects_insufficient_stock_without_partial_order(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=6)

        response = self.client.post(
            reverse('store:checkout'),
            {
                'full_name': 'Sample Shopper',
                'phone': '555-0101',
                'address': '42 Market Street',
            },
        )

        self.product.refresh_from_db()
        self.assertRedirects(response, reverse('store:cart'))
        self.assertFalse(Order.objects.exists())
        self.assertEqual(self.product.stock, 5)
        self.assertTrue(cart.items.exists())

    def test_users_cannot_view_another_users_order(self):
        other_user = get_user_model().objects.create_user(
            username='another-shopper',
            password='BrightPine!4829',
        )
        order = Order.objects.create(
            user=other_user,
            full_name='Another Shopper',
            phone='555-0110',
            address='5 Other Road',
            total_amount=Decimal('12.50'),
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            price=self.product.price,
            quantity=1,
        )

        response = self.client.get(reverse('store:order_detail', args=(order.pk,)))

        self.assertEqual(response.status_code, 404)

    def test_customer_pages_render_across_auth_cart_and_order_flows(self):
        self.assertEqual(
            self.client.get(reverse('store:product_detail', args=(self.product.pk,))).status_code,
            200,
        )
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=1)
        self.assertEqual(self.client.get(reverse('store:cart')).status_code, 200)
        self.assertEqual(self.client.get(reverse('store:checkout')).status_code, 200)

        self.client.post(
            reverse('store:checkout'),
            {
                'full_name': 'Sample Shopper',
                'phone': '555-0101',
                'address': '42 Market Street',
            },
        )
        order = Order.objects.get(user=self.user)
        self.assertEqual(self.client.get(reverse('store:my_orders')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('store:order_detail', args=(order.pk,))).status_code,
            200,
        )

        self.client.logout()
        self.assertEqual(self.client.get(reverse('store:register')).status_code, 200)
        self.assertEqual(self.client.get(reverse('store:login')).status_code, 200)

    def test_cart_rejects_duplicate_product_rows(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=1)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CartItem.objects.create(cart=cart, product=self.product, quantity=2)

    def test_home_ajax_filters_category_and_search_without_losing_heading(self):
        response = self.client.get(
            reverse('store:home'),
            {'category': self.category.pk, 'q': 'ceramic'},
            headers=self.ajax_headers,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['category_name'], 'Home')
        self.assertIn('Ceramic mug', response.json()['products_html'])
        self.assertIn('csrfmiddlewaretoken', response.json()['products_html'])
        self.assertEqual(response.json()['search_query'], 'ceramic')

    def test_ajax_add_and_update_cart_returns_stock_totals_and_count(self):
        add_response = self.client.post(
            reverse('store:add_to_cart', args=(self.product.pk,)),
            {'quantity': 2},
            headers=self.ajax_headers,
        )

        self.assertEqual(add_response.status_code, 200)
        self.assertEqual(add_response.json()['stock'], 3)
        self.assertEqual(add_response.json()['item_count'], 2)
        item = CartItem.objects.get(cart__user=self.user)

        update_response = self.client.post(
            reverse('store:update_cart_item', args=(item.pk,)),
            {'action': 'increase'},
            headers=self.ajax_headers,
        )
        self.assertEqual(update_response.status_code, 200)
        self.assertEqual(update_response.json()['quantity'], 3)
        self.assertEqual(update_response.json()['total'], '37.50')

        remove_response = self.client.post(
            reverse('store:update_cart_item', args=(item.pk,)),
            {'action': 'remove'},
            headers=self.ajax_headers,
        )
        self.assertTrue(remove_response.json()['removed'])
        self.assertEqual(remove_response.json()['item_count'], 0)
        self.assertFalse(CartItem.objects.exists())

        unavailable_response = self.client.post(
            reverse('store:add_to_cart', args=(self.product.pk,)),
            {'quantity': 6},
            headers=self.ajax_headers,
        )
        self.assertEqual(unavailable_response.status_code, 409)
        self.assertFalse(CartItem.objects.exists())

    def test_ajax_login_and_registration_validation_return_json(self):
        self.client.logout()
        login_response = self.client.post(
            reverse('store:login'),
            {'username': 'shopper', 'password': 'BrightPine!4829'},
            headers=self.ajax_headers,
        )
        self.assertEqual(login_response.status_code, 200)
        self.assertEqual(login_response.json()['redirect_url'], reverse('store:home'))

        self.client.logout()
        registration_response = self.client.post(
            reverse('store:register'),
            {'username': 'new-shopper', 'email': 'new@example.com', 'password1': 'short', 'password2': 'different'},
            headers=self.ajax_headers,
        )
        self.assertEqual(registration_response.status_code, 400)
        self.assertIn('password2', registration_response.json()['errors'])

        registration_response = self.client.post(
            reverse('store:register'),
            {
                'username': 'new-shopper',
                'email': 'new@example.com',
                'password1': 'PlentyStrong!238',
                'password2': 'PlentyStrong!238',
            },
            headers=self.ajax_headers,
        )
        self.assertEqual(registration_response.status_code, 200)
        self.assertEqual(registration_response.json()['redirect_url'], reverse('store:home'))
        self.assertEqual(
            self.client.session.get('_auth_user_id'),
            str(get_user_model().objects.get(username='new-shopper').pk),
        )

    def test_ajax_checkout_places_order_and_refreshes_orders(self):
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)
        response = self.client.post(
            reverse('store:checkout'),
            {
                'full_name': 'Sample Shopper',
                'phone': '555-0101',
                'address': '42 Market Street',
            },
            headers=self.ajax_headers,
        )

        self.assertEqual(response.status_code, 201)
        order_id = response.json()['order_id']
        self.assertFalse(cart.items.exists())
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)

        orders_response = self.client.get(reverse('store:my_orders'), headers=self.ajax_headers)
        self.assertEqual(orders_response.json()['orders'][0]['status'], Order.Status.PENDING)
        detail_response = self.client.get(
            reverse('store:order_detail', args=(order_id,)),
            headers=self.ajax_headers,
        )
        self.assertEqual(detail_response.json()['status_display'], 'Pending')
        confirmation_page = self.client.get(reverse('store:order_detail', args=(order_id,)))
        self.assertContains(confirmation_page, 'Your order has been placed successfully.')

        order = Order.objects.get(pk=order_id)
        order.status = Order.Status.SHIPPED
        order.save(update_fields=('status',))
        refreshed_detail = self.client.get(
            reverse('store:order_detail', args=(order_id,)),
            headers=self.ajax_headers,
        )
        self.assertEqual(refreshed_detail.json()['status_display'], 'Shipped')

    def test_ajax_logout_and_csrf_protection(self):
        logout_response = self.client.post(reverse('store:logout'), headers=self.ajax_headers)
        self.assertEqual(logout_response.status_code, 200)
        self.assertFalse(self.client.session.get('_auth_user_id'))

        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.user)
        response = csrf_client.post(
            reverse('store:add_to_cart', args=(self.product.pk,)),
            {'quantity': 1},
            headers=self.ajax_headers,
        )
        self.assertEqual(response.status_code, 403)
