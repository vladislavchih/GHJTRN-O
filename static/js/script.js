
document.addEventListener('DOMContentLoaded', function() {

    const animatedElements = document.querySelectorAll('.animate-pop-in, .animate-slide-in-left, .animate-slide-in-right');

    animatedElements.forEach((element, index) => {

        element.style.animationDelay = `${index * 0.1}s`;
    });


    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    const confirmForms = document.querySelectorAll('form[data-confirm]');
    confirmForms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const message = this.getAttribute('data-confirm');
            if (!confirm(message || 'Вы уверены?')) {
                e.preventDefault();
            }
        });
    });

    document.querySelectorAll('.add-to-cart').forEach(button => {
        button.addEventListener('click', function() {
            const productId = this.getAttribute('data-product-id');
            addToCart(productId);
        });
    });

    document.querySelectorAll('.remove-from-cart').forEach(button => {
        button.addEventListener('click', function() {
            const cartId = this.getAttribute('data-cart-id');
            removeFromCart(cartId);
        });
    });

    document.querySelectorAll('.add-to-favorites').forEach(button => {
        button.addEventListener('click', function() {
            const productId = this.getAttribute('data-product-id');
            addToFavorites(productId);
        });
    });

    document.querySelectorAll('.remove-from-favorites').forEach(button => {
        button.addEventListener('click', function() {
            const favoriteId = this.getAttribute('data-favorite-id');
            removeFromFavorites(favoriteId);
        });
    });
});

function showNotification(message, type = 'success') {

    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = `
        top: 20px;
        right: 20px;
        z-index: 1050;
        min-width: 300px;
    `;
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    document.body.appendChild(notification);

    setTimeout(() => {
        if (notification.parentNode) {
            notification.parentNode.removeChild(notification);
        }
    }, 5000);
}

function setupAvatarPreview() {
    const avatarInput = document.querySelector('input[name="avatar"]');
    const avatarPreview = document.querySelector('.avatar-img');

    if (avatarInput && avatarPreview) {
        avatarInput.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    avatarPreview.src = e.target.result;
                };
                reader.readAsDataURL(file);
            }
        });
    }
}

function addToCart(productId) {
    fetch(`/add_to_cart/${productId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Товар добавлен в корзину', 'success');

            const cartBadge = document.querySelector('.nav-link[href="/cart"] .badge');
            if (cartBadge) {
                cartBadge.textContent = data.cart_count;
            } else {
                const cartLink = document.querySelector('.nav-link[href="/cart"]');
                if (cartLink && data.cart_count > 0) {
                    cartLink.innerHTML += ` <span class="badge bg-theme-secondary">${data.cart_count}</span>`;
                }
            }
        } else {
            showNotification(data.message, 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('Произошла ошибка', 'error');
    });
}


function removeFromCart(cartId) {
    fetch(`/remove_from_cart/${cartId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Товар удален из корзины', 'success');

            const cartBadge = document.querySelector('.nav-link[href="/cart"] .badge');
            if (cartBadge) {
                if (data.cart_count > 0) {
                    cartBadge.textContent = data.cart_count;
                } else {
                    cartBadge.remove();
                }
            }

            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            showNotification(data.message, 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('Произошла ошибка', 'error');
    });
}


function addToFavorites(productId) {
    fetch(`/add_to_favorites/${productId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Товар добавлен в избранное', 'success');

            const favoritesBadge = document.querySelector('.nav-link[href="/favorites"] .badge');
            if (favoritesBadge) {
                favoritesBadge.textContent = data.favorites_count;
            } else {
                const favoritesLink = document.querySelector('.nav-link[href="/favorites"]');
                if (favoritesLink && data.favorites_count > 0) {
                    favoritesLink.innerHTML += ` <span class="badge bg-theme-secondary">${data.favorites_count}</span>`;
                }
            }
        } else {
            showNotification(data.message, 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('Произошла ошибка', 'error');
    });
}


function removeFromFavorites(favoriteId) {
    fetch(`/remove_from_favorites/${favoriteId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Товар удален из избранного', 'success');

            const favoritesBadge = document.querySelector('.nav-link[href="/favorites"] .badge');
            if (favoritesBadge) {
                if (data.favorites_count > 0) {
                    favoritesBadge.textContent = data.favorites_count;
                } else {
                    favoritesBadge.remove();
                }
            }

            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            showNotification(data.message, 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('Произошла ошибка', 'error');
    });
}

document.addEventListener('DOMContentLoaded', setupAvatarPreview);