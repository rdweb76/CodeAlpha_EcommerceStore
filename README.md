# Northstar Market -- Django Grocery E-commerce Website

A Django-based grocery and everyday essentials shopping website. This
README explains what the project contains, the original/core
functionality, and the additional AJAX improvements implemented during
development.

## 1. Project Overview

**Project name:** Northstar Market\
**Project type:** Grocery / E-commerce Website\
**Backend:** Python, Django\
**Frontend:** HTML, CSS, JavaScript\
**Database:** SQLite (current development setup)\
**Dynamic requests:** Fetch API (AJAX)\
**Authentication:** Django authentication system

The website allows customers to browse products, manage a shopping cart,
place orders, and review their orders. Administrators manage the store
through Django Admin.

## 2. Core Features

### Customer / Storefront

-   Home page displaying active product categories and products.
-   Browse products by category.
-   Product search.
-   Product detail page with product information, image, price, and
    stock availability.
-   Customer registration, login, and logout.
-   Add products to the shopping cart.
-   Update product quantities in the cart.
-   Remove products from the cart.
-   View cart totals.
-   Checkout form to provide customer and delivery details.
-   Place an order.
-   View the customer's order list and order details/status.

### Store Management

The Django Admin interface is used to manage store data, including:

-   Categories.
-   Products and product information.
-   Product images and stock.
-   Customer orders and order status.

Admin operations continue to use Django Admin's native forms, permission
checks, and image-upload workflow.

## 3. Additional Work Implemented: AJAX

AJAX functionality was added to the customer-facing website so that
common actions can complete without reloading the entire page.

### Home Page

-   Category filtering without a full page reload.
-   Product search and result updates without a full page reload.
-   Update the selected category heading and active category appearance.
-   Keep the browser URL synchronized with category selection.
-   Support browser Back and Forward navigation for category/search
    navigation.

### Products and Shopping Cart

-   Add to Cart using AJAX.
-   Display stock availability and success/error feedback.
-   Update cart quantities using AJAX.
-   Remove cart items using AJAX.
-   Update cart totals and cart item count dynamically.

### Customer Accounts

-   Signup form submission and validation feedback using AJAX.
-   Login form submission and validation feedback using AJAX.
-   Logout using AJAX.
-   Preserve the appropriate success/error handling and redirects.

### Checkout and Orders

-   Submit checkout details using AJAX.
-   Display validation feedback.
-   Place an order and show order confirmation.
-   Refresh/update order-list and order-status information without a
    full page reload where supported.

### Important AJAX Scope Note

AJAX improvements apply to the customer-facing features listed above.
The Django Admin interface was intentionally left unchanged. Admin
category/product CRUD, stock management, and order-status actions use
Django Admin's native workflow and may reload the page.

## 4. Technical and Security Considerations

-   Django handles server-side business logic and data operations.
-   Fetch API is used for AJAX requests.
-   POST requests retain Django CSRF protection.
-   Django authentication and permission checks are retained.
-   Existing models and database migrations were not changed as part of
    the AJAX implementation.
-   Existing CSS and visual design were kept unchanged during the AJAX
    update.
-   JavaScript is maintained in separate static files.
-   A product-grid partial template (`_product_grid.html`) was added for
    the category/product results.
-   The previous `checkout.js` file was removed after its
    responsibilities were handled by the shared AJAX handler.

## 5. Main Project Areas

The implementation includes the following important areas:

-   `views.py` -- Django views and server-side request handling.
-   `urls.py` -- URL routes.
-   `settings.py` -- Django project configuration.
-   `tests.py` -- automated tests.
-   `templates/` -- page templates and reusable/partial templates.
-   `static/ecommerce/js/` -- frontend JavaScript and AJAX behavior.
-   `README.md` -- project documentation.

Exact filenames and folders may vary slightly with the current project
structure.

## 6. Testing Report

According to the implementation and test report:

-   `python manage.py check` completed successfully.
-   `python manage.py test store` completed with **14 tests passing**.
-   JavaScript syntax checks completed successfully.
-   Tests covered AJAX validation, stock/cart behavior, checkout, order
    refresh, authentication, and CSRF handling.

These are the reported results from the development session. Run the
checks again after making future code changes.

## 7. Features Not Included / Current Limitations

-   No online payment gateway has been implemented.
-   No wishlist, coupons, product reviews, or chat system is included.
-   No email notification workflow is included.
-   Django Admin actions have not been converted to AJAX.
-   The current development database is SQLite; production database
    configuration may be different.

## 8. Run the Project Locally

Activate the project's virtual environment, then run:

``` bash
python manage.py migrate
python manage.py runserver
```

Open the local development address shown in the terminal, usually:

``` text
http://127.0.0.1:8000/
```

If dependencies are listed in a `requirements.txt` file, install them in
the virtual environment before starting the project:

``` bash
pip install -r requirements.txt
```

## 9. Project Summary

Northstar Market is a Django grocery e-commerce project with customer
accounts, product browsing, category filtering, cart management,
checkout, and order tracking.

The additional AJAX implementation improves the customer experience by
updating key storefront, account, cart, checkout, and order interactions
without a full-page reload. Django Admin remains native and
permission-checked.
