const cartLayout = document.querySelector('.cart-layout');
const emptyCart = document.querySelector('.empty-state');
const cartTotal = document.querySelector('#cart-total');
const grandTotal = document.querySelector('#cart-grand-total');

function updateCartCount(count) {
    const indicator = document.querySelector('#cart-count');
    if (!indicator) return;
    indicator.textContent = `(${count})`;
    indicator.hidden = count < 1;
}

function updateTotals(total) {
    const formatted = `$${Number(total).toFixed(2)}`;
    if (cartTotal) cartTotal.textContent = formatted;
    if (grandTotal) grandTotal.textContent = formatted;
}

function previewCartTotals() {
    const total = [...document.querySelectorAll('.cart-item[data-price]')].reduce((sum, item) => {
        const quantity = Number(item.querySelector('input[name="quantity"]')?.value);
        const subtotal = Number(item.dataset.price) * (Number.isFinite(quantity) && quantity > 0 ? quantity : 0);
        const subtotalElement = item.querySelector('.item-subtotal');
        if (subtotalElement) subtotalElement.textContent = `$${subtotal.toFixed(2)}`;
        return sum + subtotal;
    }, 0);
    updateTotals(total);
}

document.querySelectorAll('.cart-item input[name="quantity"]').forEach((input) => {
    input.addEventListener('input', previewCartTotals);
});

document.addEventListener('store:ajaxresponse', (event) => {
    const { data } = event.detail;
    const item = event.target.closest('.cart-item');
    if (!data.ok) {
        if (item && data.stock !== undefined) {
            item.dataset.stock = String(data.stock);
            const stockText = item.querySelector('.cart-item-info > .muted');
            if (stockText) {
                stockText.textContent = `$${Number(item.dataset.price).toFixed(2)} each · ${data.stock} in stock`;
            }
            const warning = item.querySelector('.stock-warning');
            if (warning) warning.hidden = data.available !== false;
        }
        return;
    }
    if (!Number.isFinite(Number(data.total))) return;
    updateTotals(data.total);
    updateCartCount(data.item_count);

    if (!item) return;
    if (data.removed) {
        item.remove();
        const hasItems = Boolean(document.querySelector('.cart-item'));
        if (cartLayout) cartLayout.hidden = !hasItems;
        if (emptyCart) emptyCart.hidden = hasItems;
        return;
    }

    const quantity = item.querySelector('input[name="quantity"]');
    if (quantity) quantity.value = String(data.quantity);
    item.dataset.stock = String(data.stock);
    const warning = item.querySelector('.stock-warning');
    if (warning) warning.hidden = data.available;
    const subtotal = item.querySelector('.item-subtotal');
    if (subtotal) subtotal.textContent = `$${Number(data.subtotal).toFixed(2)}`;
});
