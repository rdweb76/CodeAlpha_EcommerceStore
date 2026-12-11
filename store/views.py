from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView, LogoutView, redirect_to_login
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Prefetch, Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import CartQuantityForm, CheckoutForm, RegistrationForm
from .models import Cart, CartItem, Category, Order, OrderItem, Product


def _wants_json(request):
    return (
        request.headers.get('x-requested-with') == 'XMLHttpRequest'
        or 'application/json' in request.headers.get('accept', '')
    )


def _form_errors(form):
    return {
        field: [str(error) for error in errors]
        for field, errors in form.errors.items()
    }


def _ajax_response(request, data, status=200):
    if _wants_json(request):
        return JsonResponse(data, status=status)
    return None


def cart_item_count(request):
    if not request.user.is_authenticated:
        return {'cart_item_count': 0}
    count = CartItem.objects.filter(cart__user=request.user).aggregate(
        count=Sum('quantity')
    )['count'] or 0
    return {'cart_item_count': count}


def _cart_summary(cart):
    items = list(cart.items.select_related('product').all())
    return {
        'total': sum((item.subtotal for item in items), Decimal('0.00')),
        'item_count': sum(item.quantity for item in items),
    }


def home(request):
    categories = Category.objects.filter(status=Category.Status.ACTIVE)
    products = Product.objects.filter(
        status=Product.Status.ACTIVE,
        category__status=Category.Status.ACTIVE,
    ).select_related('category')
    search_query = request.GET.get('q', '').strip()
    selected_category = None
    category_id = request.GET.get('category')
    if category_id:
        selected_category = (
            categories.filter(pk=category_id).first()
            if category_id.isdecimal()
            else None
        )
        if selected_category is None:
            products = products.none()
        else:
            products = products.filter(category=selected_category)
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(category__name__icontains=search_query)
        )

    context = {
        'categories': categories,
        'products': products,
        'selected_category': selected_category,
        'search_query': search_query,
    }
    if _wants_json(request):
        return JsonResponse({
            'ok': True,
            'products_html': render_to_string(
                'store/_product_grid.html',
                context,
                request=request,
            ),
            'category_id': selected_category.pk if selected_category else None,
            'category_name': selected_category.name if selected_category else None,
            'search_query': search_query,
        })
    return render(
        request,
        'store/home.html',
        context,
    )


def product_detail(request, pk):
    product = get_object_or_404(
        Product.objects.select_related('category'),
        pk=pk,
        status=Product.Status.ACTIVE,
        category__status=Category.Status.ACTIVE,
    )
    return render(request, 'store/product_detail.html', {'product': product})


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(
        Product,
        pk=product_id,
        status=Product.Status.ACTIVE,
        category__status=Category.Status.ACTIVE,
    )
    if not request.user.is_authenticated:
        if _wants_json(request):
            return JsonResponse({
                'ok': False,
                'message': 'Log in to add products to your cart.',
                'redirect_url': f'{reverse("store:login")}?next={reverse("store:product_detail", args=(product_id,))}',
            }, status=401)
        messages.info(request, 'Log in to add products to your cart.')
        return redirect_to_login(
            reverse('store:product_detail', args=(product_id,)),
            login_url=reverse('store:login'),
        )
    form = CartQuantityForm(request.POST)
    if not form.is_valid():
        response = _ajax_response(request, {
            'ok': False,
            'message': 'Enter a valid quantity.',
            'errors': _form_errors(form),
        }, status=400)
        if response:
            return response
        messages.error(request, 'Enter a valid quantity.')
        return redirect('store:product_detail', pk=product.pk)

    quantity = form.cleaned_data['quantity']
    with transaction.atomic():
        product = Product.objects.select_for_update().select_related('category').get(pk=product.pk)
        cart, _ = Cart.objects.select_for_update().get_or_create(user=request.user)
        item = CartItem.objects.filter(cart=cart, product=product).first()
        new_quantity = quantity + (item.quantity if item else 0)
        if (
            product.status != Product.Status.ACTIVE
            or product.category.status != Category.Status.ACTIVE
            or new_quantity > product.stock
        ):
            response = _ajax_response(request, {
                'ok': False,
                'message': 'The requested quantity is not available in stock.',
                'stock': max(product.stock - (item.quantity if item else 0), 0),
                'available': product.stock > (item.quantity if item else 0),
            }, status=409)
            if response:
                return response
            messages.error(request, 'The requested quantity is not available in stock.')
            return redirect('store:product_detail', pk=product.pk)
        if item:
            item.quantity = new_quantity
            item.save(update_fields=('quantity',))
        else:
            CartItem.objects.create(cart=cart, product=product, quantity=quantity)

    message = f'{product.name} was added to your cart.'
    if _wants_json(request):
        summary = _cart_summary(cart)
        return JsonResponse({
            'ok': True,
            'message': message,
            'stock': product.stock - new_quantity,
            'available': product.stock - new_quantity > 0,
            'item_count': summary['item_count'],
            'total': str(summary['total']),
        })
    messages.success(request, message)
    return redirect('store:cart')


@login_required
def cart_view(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    items = list(
        cart.items.select_related('product', 'product__category').all()
    )
    total = sum((item.subtotal for item in items), Decimal('0.00'))
    return render(request, 'store/cart.html', {'cart': cart, 'items': items, 'total': total})


@require_POST
def update_cart_item(request, item_id):
    if not request.user.is_authenticated:
        if _wants_json(request):
            return JsonResponse({
                'ok': False,
                'message': 'Log in to update your cart.',
                'redirect_url': f'{reverse("store:login")}?next={reverse("store:cart")}',
            }, status=401)
        messages.info(request, 'Log in to update your cart.')
        return redirect_to_login(
            reverse('store:cart'),
            login_url=reverse('store:login'),
        )
    cart, _ = Cart.objects.get_or_create(user=request.user)
    item = get_object_or_404(
        CartItem.objects.select_related('product'),
        pk=item_id,
        cart=cart,
    )
    action = request.POST.get('action')

    if action == 'remove':
        product_name = item.product.name
        item.delete()
        message = f'{product_name} was removed from your cart.'
        if _wants_json(request):
            summary = _cart_summary(cart)
            return JsonResponse({
                'ok': True,
                'message': message,
                'removed': True,
                'item_id': item.pk,
                'item_count': summary['item_count'],
                'total': str(summary['total']),
            })
        messages.success(request, message)
        return redirect('store:cart')

    if action == 'increase':
        new_quantity = item.quantity + 1
    elif action == 'decrease':
        new_quantity = item.quantity - 1
    elif action == 'set':
        form = CartQuantityForm(request.POST)
        if not form.is_valid():
            response = _ajax_response(request, {
                'ok': False,
                'message': 'Enter a quantity of at least one.',
                'errors': _form_errors(form),
            }, status=400)
            if response:
                return response
            messages.error(request, 'Enter a quantity of at least one.')
            return redirect('store:cart')
        new_quantity = form.cleaned_data['quantity']
    else:
        response = _ajax_response(request, {
            'ok': False,
            'message': 'Choose a valid cart action.',
        }, status=400)
        if response:
            return response
        messages.error(request, 'Choose a valid cart action.')
        return redirect('store:cart')

    message = ''
    if new_quantity < 1:
        item.delete()
        message = f'{item.product.name} was removed from your cart.'
        removed = True
    elif (
        item.product.status != Product.Status.ACTIVE
        or new_quantity > item.product.stock
    ):
        message = f'Only {item.product.stock} {item.product.name} available in stock.'
        response = _ajax_response(request, {
            'ok': False,
            'message': message,
            'stock': item.product.stock,
            'available': False,
        }, status=409)
        if response:
            return response
        messages.error(request, message)
        return redirect('store:cart')
    else:
        item.quantity = new_quantity
        item.save(update_fields=('quantity',))
        message = 'Your cart was updated.'
        removed = False
    if _wants_json(request):
        summary = _cart_summary(cart)
        return JsonResponse({
            'ok': True,
            'message': message,
            'removed': removed,
            'item_id': item.pk,
            'quantity': new_quantity,
            'subtotal': str(item.subtotal) if not removed else '0.00',
            'stock': item.product.stock,
            'available': True,
            'item_count': summary['item_count'],
            'total': str(summary['total']),
        })
    if message:
        messages.success(request, message)
    return redirect('store:cart')


class StoreLoginView(LoginView):
    template_name = 'store/login.html'
    authentication_form = AuthenticationForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        if _wants_json(self.request):
            messages.success(self.request, 'You are now logged in.')
            return JsonResponse({
                'ok': True,
                'message': 'You are now logged in.',
                'redirect_url': response.url,
            })
        return response

    def form_invalid(self, form):
        if _wants_json(self.request):
            return JsonResponse({
                'ok': False,
                'message': 'Please correct the errors and try again.',
                'errors': _form_errors(form),
            }, status=400)
        return super().form_invalid(form)


class StoreLogoutView(LogoutView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if _wants_json(request):
            messages.success(request, 'You have been logged out.')
            return JsonResponse({
                'ok': True,
                'message': 'You have been logged out.',
                'redirect_url': response.url,
            })
        return response


def register(request):
    if request.user.is_authenticated:
        return redirect('store:home')
    form = RegistrationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        if _wants_json(request):
            messages.success(request, 'Your account is ready. Welcome!')
            return JsonResponse({
                'ok': True,
                'message': 'Your account is ready. Welcome!',
                'redirect_url': reverse('store:home'),
            })
        messages.success(request, 'Your account is ready. Welcome!')
        return redirect('store:home')
    if request.method == 'POST' and _wants_json(request):
        return JsonResponse({
            'ok': False,
            'message': 'Please correct the errors and try again.',
            'errors': _form_errors(form),
        }, status=400)
    return render(request, 'store/register.html', {'form': form})


@login_required
def checkout(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    if not cart.items.exists():
        response = _ajax_response(request, {
            'ok': False,
            'message': 'Your cart is empty.',
            'redirect_url': reverse('store:cart'),
        }, status=400)
        if response:
            return response
        messages.info(request, 'Your cart is empty.')
        return redirect('store:cart')

    form = CheckoutForm(request.POST or None, initial={
        'full_name': request.user.get_full_name(),
    })
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                items = list(
                    CartItem.objects.filter(cart=cart)
                    .select_related('product')
                    .select_for_update()
                )
                if not items:
                    raise ValidationError('Your cart is empty.')

                total = Decimal('0.00')
                for item in items:
                    product = Product.objects.select_for_update().get(pk=item.product_id)
                    if (
                        product.status != Product.Status.ACTIVE
                        or product.category.status != Category.Status.ACTIVE
                        or item.quantity > product.stock
                    ):
                        raise ValidationError(
                            f'{product.name} no longer has enough stock. Please update your cart.'
                        )
                    item.product = product
                    total += product.price * item.quantity

                order = Order.objects.create(
                    user=request.user,
                    full_name=form.cleaned_data['full_name'],
                    phone=form.cleaned_data['phone'],
                    address=form.cleaned_data['address'],
                    total_amount=total,
                )
                for item in items:
                    updated = Product.objects.filter(
                        pk=item.product_id,
                        status=Product.Status.ACTIVE,
                        category__status=Category.Status.ACTIVE,
                        stock__gte=item.quantity,
                    ).update(stock=F('stock') - item.quantity)
                    if updated != 1:
                        raise ValidationError(
                            f'{item.product.name} is no longer available in the requested quantity.'
                        )
                    OrderItem.objects.create(
                        order=order,
                        product=item.product,
                        product_name=item.product.name,
                        price=item.product.price,
                        quantity=item.quantity,
                    )

                CartItem.objects.filter(cart=cart).delete()
        except ValidationError as error:
            if _wants_json(request):
                return JsonResponse({
                    'ok': False,
                    'message': ' '.join(error.messages),
                }, status=409)
            for message in error.messages:
                messages.error(request, message)
            return redirect('store:cart')

        if _wants_json(request):
            messages.success(request, 'Your order has been placed successfully.')
            return JsonResponse({
                'ok': True,
                'message': 'Your order has been placed successfully.',
                'redirect_url': reverse('store:order_detail', args=(order.pk,)),
                'order_id': order.pk,
            }, status=201)
        messages.success(request, 'Your order has been placed successfully.')
        return redirect('store:order_detail', pk=order.pk)

    items = list(cart.items.select_related('product').all())
    total = sum((item.subtotal for item in items), Decimal('0.00'))
    if request.method == 'POST' and _wants_json(request):
        return JsonResponse({
            'ok': False,
            'message': 'Please correct the errors and try again.',
            'errors': _form_errors(form),
        }, status=400)
    return render(
        request,
        'store/checkout.html',
        {'form': form, 'items': items, 'total': total},
    )


@login_required
def my_orders(request):
    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related(Prefetch('items', queryset=OrderItem.objects.all()))
    )
    if _wants_json(request):
        return JsonResponse({
            'ok': True,
            'orders': [{
                'id': order.pk,
                'created_at': order.created_at.strftime('%B %d, %Y').replace(' 0', ' '),
                'status': order.status,
                'status_display': order.get_status_display(),
                'total': str(order.total_amount),
                'item_count': order.items.count(),
                'full_name': order.full_name,
                'detail_url': reverse('store:order_detail', args=(order.pk,)),
            } for order in orders],
        })
    return render(
        request,
        'store/my_orders.html',
        {'orders': orders, 'status_choices': Order.Status.choices},
    )


@login_required
def order_detail(request, pk):
    order = get_object_or_404(
        Order.objects.prefetch_related('items'),
        pk=pk,
        user=request.user,
    )
    if _wants_json(request):
        return JsonResponse({
            'ok': True,
            'id': order.pk,
            'status': order.status,
            'status_display': order.get_status_display(),
        })
    return render(request, 'store/order_detail.html', {'order': order})
