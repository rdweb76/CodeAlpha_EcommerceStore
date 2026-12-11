const navigationToggle = document.querySelector('.nav-toggle');
const primaryNavigation = document.querySelector('#primary-nav');

if (navigationToggle && primaryNavigation) {
    navigationToggle.addEventListener('click', () => {
        const isOpen = navigationToggle.getAttribute('aria-expanded') === 'true';
        navigationToggle.setAttribute('aria-expanded', String(!isOpen));
        primaryNavigation.classList.toggle('is-open', !isOpen);
    });
}

function showAjaxMessage(message, type) {
    const stack = document.querySelector('#ajax-messages');
    if (!stack || !message) return;
    stack.replaceChildren();
    const notice = document.createElement('div');
    notice.className = `message message-${type || 'info'}`;
    notice.textContent = message;
    stack.append(notice);
}

function clearFormErrors(form) {
    form.querySelectorAll('.ajax-field-message, .ajax-form-errors').forEach((node) => node.remove());
    form.querySelectorAll('.field-error').forEach((field) => field.classList.remove('field-error'));
}

function renderFormErrors(form, errors) {
    clearFormErrors(form);
    Object.entries(errors || {}).forEach(([name, messages]) => {
        if (name === '__all__' || name === 'non_field_errors') {
            const wrapper = document.createElement('div');
            wrapper.className = 'form-errors ajax-form-errors';
            (messages || []).forEach((message) => {
                const paragraph = document.createElement('p');
                paragraph.textContent = message;
                wrapper.append(paragraph);
            });
            form.prepend(wrapper);
            return;
        }
        const input = Array.from(form.elements).find((element) => element.name === name);
        if (!input) return;
        const field = input.closest('.form-field');
        if (!field) return;
        field.classList.add('field-error');
        (messages || []).forEach((message) => {
            const error = document.createElement('p');
            error.className = 'field-message ajax-field-message';
            error.textContent = message;
            field.append(error);
        });
    });
}

async function ajaxRequest(url, options) {
    const response = await fetch(url, {
        credentials: 'same-origin',
        cache: 'no-store',
        ...options,
        headers: {
            Accept: 'application/json',
            'X-Requested-With': 'XMLHttpRequest',
            ...(options && options.headers),
        },
    });
    if (response.redirected && !response.headers.get('content-type')?.includes('application/json')) {
        window.location.assign(response.url);
        return null;
    }
    const contentType = response.headers.get('content-type') || '';
    if (!contentType.includes('application/json')) {
        throw new Error('The server returned an unexpected response. Please try again.');
    }
    const data = await response.json();
    if (data.redirect_url) {
        window.location.assign(data.redirect_url);
        return data;
    }
    if (!response.ok || data.ok === false) {
        showAjaxMessage(data.message || 'The request could not be completed.', 'error');
    } else if (data.message) {
        showAjaxMessage(data.message, 'success');
    }
    return data;
}

async function submitAjaxForm(form, submitter) {
    const data = new FormData(form);
    if (submitter && submitter.name) data.set(submitter.name, submitter.value);
    if (!submitter && form.classList.contains('cart-quantity-form')) data.set('action', 'set');

    const button = submitter || form.querySelector('button[type="submit"], input[type="submit"]');
    const originalText = button && button.textContent;
    const originalDisabled = button && button.disabled;
    if (button) {
        button.disabled = true;
        button.setAttribute('aria-busy', 'true');
        if (button.textContent) button.textContent = form.dataset.loadingText || 'Loading…';
    }
    clearFormErrors(form);
    let result;
    try {
        result = await ajaxRequest(form.action, {
            method: (form.method || 'POST').toUpperCase(),
            body: data,
        });
        if (result && result.errors) renderFormErrors(form, result.errors);
        if (result) {
            form.dispatchEvent(new CustomEvent('store:ajaxresponse', {
                bubbles: true,
                detail: { data: result, submitter },
            }));
        }
    } catch (error) {
        showAjaxMessage(error.message, 'error');
    } finally {
        if (button && button.isConnected) {
            button.removeAttribute('aria-busy');
            const addFormUnavailable = result && result.available === false
                && form.matches('.add-form, .product-add-form');
            button.disabled = addFormUnavailable || originalDisabled;
            if (!addFormUnavailable && originalText) button.textContent = originalText;
        }
    }
}

document.addEventListener('submit', (event) => {
    const form = event.target.closest('form[data-ajax]');
    if (!form) return;
    event.preventDefault();
    if (!form.reportValidity()) return;
    submitAjaxForm(form, event.submitter);
});

window.storeAjax = {
    getJSON(url) {
        return ajaxRequest(url, { method: 'GET' });
    },
    notify: showAjaxMessage,
};
