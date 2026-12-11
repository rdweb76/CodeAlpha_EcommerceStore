const productSearch = document.querySelector('#product-search');
const productGrid = document.querySelector('#product-grid');
const categoryList = document.querySelector('.category-list');
const productsHeading = document.querySelector('#products-heading');
const productsEyebrow = productsHeading?.previousElementSibling;
const viewAllProducts = document.querySelector('#view-all-products');
const productLoading = document.querySelector('#product-loading');

let searchTimer;
let requestNumber = 0;

function currentHomeUrl() {
    const url = new URL(window.location.href);
    if (productSearch && productSearch.value.trim()) {
        url.searchParams.set('q', productSearch.value.trim());
    } else {
        url.searchParams.delete('q');
    }
    return url;
}

async function loadProducts(url, historyMode) {
    const requestId = ++requestNumber;
    productGrid.setAttribute('aria-busy', 'true');
    if (productLoading) productLoading.hidden = false;
    try {
        const data = await window.storeAjax.getJSON(url);
        if (!data || requestId !== requestNumber) return;

        productGrid.innerHTML = data.products_html;
        const selectedId = data.category_id === null ? null : String(data.category_id);
        categoryList.querySelectorAll('[data-category-id]').forEach((category) => {
            const active = category.dataset.categoryId === selectedId;
            category.classList.toggle('category-selected', active);
            category.setAttribute('aria-pressed', String(active));
        });
        productsHeading.textContent = selectedId ? data.category_name : 'Thoughtful picks';
        productsEyebrow.textContent = selectedId ? 'Browsing category' : 'The collection';
        viewAllProducts.hidden = !selectedId;
        if (productSearch && productSearch.value.trim() !== data.search_query) {
            productSearch.value = data.search_query;
        }

        if (historyMode === 'push') {
            window.history.pushState({}, '', url);
        } else if (historyMode === 'replace') {
            window.history.replaceState({}, '', url);
        }
    } catch (error) {
        window.storeAjax.notify(error.message, 'error');
    } finally {
        if (requestId === requestNumber) {
            productGrid.removeAttribute('aria-busy');
            if (productLoading) productLoading.hidden = true;
        }
    }
}

if (productSearch && productGrid && categoryList && productsHeading && window.storeAjax) {
    productSearch.addEventListener('input', () => {
        window.clearTimeout(searchTimer);
        searchTimer = window.setTimeout(() => {
            loadProducts(currentHomeUrl(), 'replace');
        }, 250);
    });

    categoryList.addEventListener('click', (event) => {
        const category = event.target.closest('a[data-category-id]');
        if (!category || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        const url = currentHomeUrl();
        url.searchParams.set('category', category.dataset.categoryId);
        loadProducts(url, 'push');
    });

    viewAllProducts?.addEventListener('click', (event) => {
        if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        const url = currentHomeUrl();
        url.searchParams.delete('category');
        loadProducts(url, 'push');
    });

    window.addEventListener('popstate', () => {
        productSearch.value = new URL(window.location.href).searchParams.get('q') || '';
        loadProducts(window.location.href, 'none');
    });

    document.addEventListener('store:ajaxresponse', (event) => {
        const { data } = event.detail;
        if (!event.target.matches('.product-add-form')) return;
        if (data.ok) {
            const count = document.querySelector('#cart-count');
            if (count) {
                count.textContent = `(${data.item_count})`;
                count.hidden = data.item_count < 1;
            }
        }
        const card = event.target.closest('.product-card');
        if (card) card.dataset.stock = String(data.stock);
        const button = event.target.querySelector('button[type="submit"]');
        if (button && data.available === false) {
            button.disabled = true;
            button.className = 'button button-disabled product-add-button';
            button.textContent = 'Out of stock';
        } else if (button && data.available === true) {
            button.disabled = false;
            button.className = 'button button-primary';
            button.textContent = 'Add to cart';
        }
    });
}

// Keep category horizontal scrolling, wheel support, and mouse dragging.
if (categoryList) {
    let isDragging = false;
    let hasDragged = false;
    let suppressClick = false;
    let startX = 0;
    let scrollStart = 0;

    categoryList.addEventListener('wheel', (event) => {
        event.preventDefault();
        categoryList.scrollLeft += event.deltaY;
    }, { passive: false });

    categoryList.addEventListener('dragstart', (event) => {
        event.preventDefault();
    });

    categoryList.addEventListener('pointerdown', (event) => {
        if (event.pointerType !== 'mouse' || event.button !== 0) return;
        isDragging = true;
        hasDragged = false;
        startX = event.clientX;
        scrollStart = categoryList.scrollLeft;
    });

    window.addEventListener('pointermove', (event) => {
        if (!isDragging) return;
        const distance = event.clientX - startX;
        if (Math.abs(distance) > 5) {
            hasDragged = true;
            categoryList.scrollLeft = scrollStart - distance;
        }
    });

    window.addEventListener('pointerup', () => {
        if (!isDragging) return;
        isDragging = false;
        suppressClick = hasDragged;
    });

    categoryList.addEventListener('click', (event) => {
        if (!suppressClick) return;
        event.preventDefault();
        event.stopPropagation();
        suppressClick = false;
    }, true);
}
