const quantityInput = document.querySelector('#quantity');

if (quantityInput) {
    document.querySelectorAll('[data-quantity-step]').forEach((button) => {
        button.addEventListener('click', () => {
            const minimum = Number(quantityInput.min) || 1;
            const maximum = Number(quantityInput.max) || Number.MAX_SAFE_INTEGER;
            const step = Number(button.dataset.quantityStep);
            const current = Number(quantityInput.value) || minimum;
            quantityInput.value = String(Math.min(maximum, Math.max(minimum, current + step)));
        });
    });
}

document.addEventListener('store:ajaxresponse', (event) => {
    const { data } = event.detail;
    if (!event.target.matches('.add-form')) return;

    if (data.ok) {
        const count = document.querySelector('#cart-count');
        if (count) {
            count.textContent = `(${data.item_count})`;
            count.hidden = data.item_count < 1;
        }
    }

    if (data.stock === undefined) return;
    const stockNote = document.querySelector('.stock-note');
    if (stockNote) {
        stockNote.textContent = data.available ? `${data.stock} available` : 'Currently out of stock';
        stockNote.classList.toggle('stock-out', !data.available);
    }
    if (quantityInput) {
        quantityInput.max = String(data.stock);
        quantityInput.value = String(Math.min(Number(quantityInput.value), data.stock) || 1);
    }

    const button = event.target.querySelector('button[type="submit"]');
    if (!button) return;
    button.disabled = !data.available;
    button.className = data.available
        ? 'button button-primary add-button'
        : 'button button-disabled add-button';
    button.textContent = data.available ? 'Add to cart' : 'Out of stock';
});
