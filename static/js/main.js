// CSRF Token Setup
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

const csrftoken = getCookie('csrftoken');

// Debounce Function
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// -----------------------------------------------------------------------------
// 1. Wishlist Toggling
// -----------------------------------------------------------------------------
function toggleWishlist(productId, btnElement) {
    if (!csrftoken) {
        window.location.href = '/login/?next=' + window.location.pathname;
        return;
    }
    if (btnElement.disabled) return;
    btnElement.disabled = true;
    
    fetch('/wishlist/toggle/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
            'X-CSRFToken': csrftoken
        },
        body: 'product_id=' + productId
    })
    .then(response => {
        if (response.status === 401) {
            window.location.href = '/login/?next=' + window.location.pathname;
            throw new Error('Unauthorized');
        }
        return response.json();
    })
    .then(data => {
        if (data.status === 'success') {
            // Update Navbar Count
            const countElements = document.querySelectorAll('.wishlist-count-badge');
            countElements.forEach(el => {
                el.innerText = data.count;
                el.style.display = data.count > 0 ? 'flex' : 'none';
            });
            
            // Toggle Icon Colors
            const icon = btnElement.querySelector('svg');
            if (data.action === 'added') {
                icon.classList.remove('text-gray-400');
                icon.classList.add('text-red-500', 'fill-current');
            } else {
                icon.classList.remove('text-red-500', 'fill-current');
                icon.classList.add('text-gray-400');
                // If on wishlist page, remove the card entirely
                if (window.location.pathname.includes('/wishlist/')) {
                    btnElement.closest('.product-card').remove();
                }
            }
        }
    })
    .catch(error => {
        console.error('Error toggling wishlist:', error);
        showToast('Error updating wishlist', 'error');
    })
    .finally(() => {
        btnElement.disabled = false;
    });
}

// -----------------------------------------------------------------------------
// 2. Search Autocomplete
// -----------------------------------------------------------------------------
const searchInput = document.getElementById('search-input');
const searchResults = document.getElementById('search-results');

if (searchInput && searchResults) {
    const handleSearch = debounce(function(query) {
        if (query.length < 2) {
            searchResults.innerHTML = '';
            searchResults.classList.add('hidden');
            return;
        }
        
        fetch(`/api/search/autocomplete/?q=${encodeURIComponent(query)}`)
        .then(response => response.json())
        .then(data => {
            searchResults.innerHTML = '';
            if (data.results.length === 0) {
                searchResults.innerHTML = `
                    <div class="p-4 text-sm text-gray-500 text-center">
                        No products found for "${query}"
                    </div>`;
            } else {
                let html = '<ul class="py-2 max-h-[300px] overflow-y-auto scrollbar-thin">';
                data.results.forEach(item => {
                    const imgHtml = item.image_url 
                        ? `<img src="${item.image_url}" class="w-10 h-10 rounded object-cover mr-3">`
                        : `<div class="w-10 h-10 rounded bg-gray-100 flex items-center justify-center mr-3"><svg class="w-5 h-5 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg></div>`;
                    
                    html += `
                        <li>
                            <a href="${item.url}" class="flex items-center px-4 py-2 hover:bg-gray-50 transition-colors">
                                ${imgHtml}
                                <div class="flex-1 min-w-0">
                                    <p class="text-sm font-medium text-gray-900 truncate">${item.name}</p>
                                    <p class="text-sm font-bold text-gray-700">₹${item.price.toFixed(0)}</p>
                                </div>
                            </a>
                        </li>
                    `;
                });
                html += '</ul>';
                searchResults.innerHTML = html;
            }
            searchResults.classList.remove('hidden');
        })
        .catch(err => console.error(err));
    }, 300);

    searchInput.addEventListener('input', function(e) {
        handleSearch(e.target.value);
    });

    // Close on outside click
    document.addEventListener('click', function(e) {
        if (!searchInput.contains(e.target) && !searchResults.contains(e.target)) {
            searchResults.classList.add('hidden');
        }
    });
}

// -----------------------------------------------------------------------------
// 3. Quick View Modal
// -----------------------------------------------------------------------------
function openQuickView(productId) {
    const modal = document.getElementById('quick-view-modal');
    if (!modal) return;
    
    // Show Loading State
    modal.querySelector('.modal-content').innerHTML = `
        <div class="flex items-center justify-center h-64">
            <svg class="animate-spin h-8 w-8 text-blue-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
        </div>
    `;
    modal.classList.remove('hidden');
    
    fetch(`/api/products/${productId}/quick-view/`)
    .then(response => response.json())
    .then(data => {
        const p = data.product;
        const imgHtml = p.image_url 
            ? `<img src="${p.image_url}" class="w-full h-full object-cover rounded-xl">`
            : `<div class="w-full h-full flex items-center justify-center bg-gray-100 rounded-xl"><svg class="w-16 h-16 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg></div>`;
            
        const stockHtml = p.stock > 0 
            ? `<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">In Stock (${p.stock})</span>`
            : `<span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">Out of Stock</span>`;
            
        modal.querySelector('.modal-content').innerHTML = `
            <div class="grid grid-cols-1 md:grid-cols-2 gap-8">
                <div class="aspect-square">
                    ${imgHtml}
                </div>
                <div class="flex flex-col justify-center">
                    <p class="text-sm font-bold text-blue-600 uppercase tracking-wider mb-2">${p.brand}</p>
                    <h2 class="text-2xl font-bold text-gray-900 mb-2">${p.name}</h2>
                    <div class="flex items-center gap-2 mb-6">
                        <span class="text-yellow-400 text-lg">★</span>
                        <span class="text-sm font-bold text-gray-700">${p.rating}</span>
                        <span class="text-sm text-gray-500">(${p.review_count} reviews)</span>
                        <span class="mx-2 text-gray-300">|</span>
                        ${stockHtml}
                    </div>
                    
                    <div class="flex items-end gap-3 mb-8">
                        <span class="text-3xl font-extrabold text-gray-900">₹${p.price.toFixed(0)}</span>
                        ${p.original_price > p.price ? `<span class="text-lg text-gray-500 line-through mb-1">₹${p.original_price.toFixed(0)}</span><span class="text-sm font-bold text-green-600 mb-1.5">${p.discount.toFixed(0)}% OFF</span>` : ''}
                    </div>
                    
                    <div class="flex gap-4">
                        <form action="/cart/add/${p.id}/" method="post" class="flex-1">
                            <input type="hidden" name="csrfmiddlewaretoken" value="${csrftoken}">
                            <button type="submit" ${p.stock <= 0 ? 'disabled' : ''} class="w-full flex justify-center items-center px-6 py-3 border border-transparent rounded-xl shadow-sm text-base font-bold text-white ${p.stock > 0 ? 'bg-blue-600 hover:bg-blue-700' : 'bg-gray-400 cursor-not-allowed'} transition-colors">
                                Add To Cart
                            </button>
                        </form>
                        <a href="/products/${p.slug}/" class="flex justify-center items-center px-6 py-3 border border-gray-300 rounded-xl shadow-sm text-base font-bold text-gray-700 bg-white hover:bg-gray-50 transition-colors">
                            View Full Details
                        </a>
                    </div>
                </div>
            </div>
        `;
    })
    .catch(err => console.error(err));
}

function closeQuickView() {
    const modal = document.getElementById('quick-view-modal');
    if (modal) modal.classList.add('hidden');
}

// -----------------------------------------------------------------------------
// 4. Attach Listeners
// -----------------------------------------------------------------------------
document.addEventListener('DOMContentLoaded', () => {
    // Modal close outside click
    const modal = document.getElementById('quick-view-modal');
    if (modal) {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                closeQuickView();
            }
        });
    }
});


// -----------------------------------------------------------------------------
// Toast Notifications
// -----------------------------------------------------------------------------
function showToast(message, type = 'success') {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'fixed top-5 right-5 z-[9999] flex flex-col gap-3 pointer-events-none';
        document.body.appendChild(container);
    }
    
    const toast = document.createElement('div');
    const bgClass = type === 'success' ? 'bg-emerald-500' : (type === 'error' ? 'bg-red-500' : 'bg-blue-500');
    toast.className = `toast-message px-4 py-3 rounded-lg shadow-xl text-sm font-medium text-white pointer-events-auto flex items-center justify-between gap-3 transform transition-all duration-300 translate-x-full opacity-0 ${bgClass}`;
    
    toast.innerHTML = `
        <span>${message}</span>
        <button onclick="this.parentElement.remove()" class="text-white/80 hover:text-white">
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" /></svg>
        </button>
    `;
    
    container.appendChild(toast);
    
    // Animate in
    requestAnimationFrame(() => {
        toast.classList.remove('translate-x-full', 'opacity-0');
        toast.classList.add('translate-x-0', 'opacity-100');
    });
    
    // Auto remove
    setTimeout(() => {
        toast.classList.remove('translate-x-0', 'opacity-100');
        toast.classList.add('translate-x-full', 'opacity-0');
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// -----------------------------------------------------------------------------
// AJAX Add to Cart & Reviews
// -----------------------------------------------------------------------------
document.addEventListener('submit', async (e) => {
    const form = e.target;
    
    // Add to Cart Logic
    if (form.tagName === 'FORM' && form.action && form.action.includes('/cart/add/')) {
        e.preventDefault();
        
        const formData = new FormData(form);
        const btn = form.querySelector('button[type="submit"]');
        let origText = '';
        if (btn) {
            origText = btn.innerHTML;
            btn.innerHTML = '<svg class="animate-spin -ml-1 mr-2 h-4 w-4 text-white inline-block" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path></svg> Adding...';
            btn.disabled = true;
        }

        try {
            const response = await fetch(form.action, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            });
            
            const data = await response.json();
            
            if (data.success) {
                const badges = document.querySelectorAll('.badge-animate');
                badges.forEach(badge => {
                    badge.textContent = data.cart_count;
                    badge.classList.add('scale-125');
                    setTimeout(() => badge.classList.remove('scale-125'), 300);
                });
                
                showToast(data.message || 'Product added to cart successfully', 'success');
            } else {
                showToast(data.message || 'Failed to add product to cart', 'error');
            }
        } catch (error) {
            console.error('Add to cart error:', error);
            showToast('An error occurred. Please try again.', 'error');
        } finally {
            if (btn) {
                btn.innerHTML = origText;
                btn.disabled = false;
            }
        }
    }
    
    // Add Review Logic
    if (form.tagName === 'FORM' && form.id === 'review-form') {
        e.preventDefault();
        
        const formData = new FormData(form);
        const btn = form.querySelector('button[type="submit"]');
        let origText = '';
        if (btn) {
            origText = btn.innerHTML;
            btn.innerHTML = 'Submitting...';
            btn.disabled = true;
        }

        try {
            const response = await fetch(form.action, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            });
            
            const data = await response.json();
            
            if (data.success) {
                showToast(data.message || 'Review submitted successfully!', 'success');
                setTimeout(() => window.location.reload(), 1500); // Reload to show new review
            } else {
                showToast(data.message || 'Failed to submit review', 'error');
            }
        } catch (error) {
            console.error('Review submission error:', error);
            showToast('An error occurred. Please try again.', 'error');
        } finally {
            if (btn) {
                btn.innerHTML = origText;
                btn.disabled = false;
            }
        }
    }
});
