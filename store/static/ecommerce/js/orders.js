const orderFilter = document.querySelector('#order-filter');
const ordersList = document.querySelector('#orders-list');
const orderStatusBadge = document.querySelector('[data-order-status][data-refresh-url]');

function filterOrders() {
    if (!orderFilter || !ordersList) return;
    const cards = [...ordersList.querySelectorAll('.order-card[data-status]')];
    let visibleCount = 0;
    cards.forEach((card) => {
        const matches = orderFilter.value === 'all' || card.dataset.status === orderFilter.value;
        card.hidden = !matches;
        if (matches) visibleCount += 1;
    });
    const emptyFilteredOrders = document.querySelector('#orders-empty');
    if (emptyFilteredOrders) emptyFilteredOrders.hidden = visibleCount > 0;
}

function makeOrderCard(order) {
    const article = document.createElement('article');
    article.className = 'order-card';
    article.dataset.status = order.status;

    const main = document.createElement('div');
    main.className = 'order-card-main';
    const details = document.createElement('div');
    const number = document.createElement('p');
    number.className = 'product-category';
    number.textContent = `Order #${order.id}`;
    const heading = document.createElement('h2');
    const orderLink = document.createElement('a');
    orderLink.href = order.detail_url;
    orderLink.textContent = order.created_at;
    heading.append(orderLink);
    const description = document.createElement('p');
    description.className = 'muted';
    description.textContent = `${order.item_count} item${order.item_count === 1 ? '' : 's'} · ${order.full_name}`;
    details.append(number, heading, description);

    const side = document.createElement('div');
    side.className = 'order-card-side';
    const badge = document.createElement('span');
    badge.className = `status-badge status-${order.status}`;
    badge.textContent = order.status_display;
    const total = document.createElement('strong');
    total.textContent = `$${Number(order.total).toFixed(2)}`;
    const viewLink = document.createElement('a');
    viewLink.className = 'text-link';
    viewLink.href = order.detail_url;
    viewLink.textContent = 'View details →';
    side.append(badge, total, viewLink);
    main.append(details, side);
    article.append(main);
    return article;
}

async function refreshOrders() {
    if (!window.storeAjax || document.hidden) return;
    try {
        if (ordersList) {
            const data = await window.storeAjax.getJSON(ordersList.dataset.refreshUrl);
            if (data && data.ok) {
                const cards = data.orders.map(makeOrderCard);
                ordersList.replaceChildren(...cards);
                filterOrders();
            }
        } else if (orderStatusBadge) {
            const data = await window.storeAjax.getJSON(orderStatusBadge.dataset.refreshUrl);
            if (data && data.ok) {
                orderStatusBadge.textContent = data.status_display;
                orderStatusBadge.classList.remove(
                    'status-pending',
                    'status-processing',
                    'status-shipped',
                    'status-delivered',
                    'status-cancelled',
                );
                orderStatusBadge.classList.add(`status-${data.status}`);
                orderStatusBadge.dataset.orderStatus = data.status;
            }
        }
    } catch (error) {
        window.storeAjax.notify(error.message, 'error');
    }
}

if (orderFilter) orderFilter.addEventListener('change', filterOrders);

if (ordersList || orderStatusBadge) {
    window.addEventListener('pageshow', refreshOrders);
    document.addEventListener('visibilitychange', refreshOrders);
    window.setInterval(refreshOrders, 30000);
}
