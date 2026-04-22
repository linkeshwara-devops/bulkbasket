/**
 * BulkBasket - Core JavaScript Utilities
 * API client, auth management, toast notifications
 */

// ── API Configuration ──────────────────────────────────────
const API_BASE = window.BULKBASKET_API_URL || 'http://localhost:5000/api';

// ── Auth Token Management ──────────────────────────────────
const Auth = {
  getToken()          { return localStorage.getItem('bb_access_token'); },
  getRefreshToken()   { return localStorage.getItem('bb_refresh_token'); },
  getUser()           { try { return JSON.parse(localStorage.getItem('bb_user') || 'null'); } catch { return null; } },

  setSession(data) {
    localStorage.setItem('bb_access_token',  data.access_token);
    localStorage.setItem('bb_refresh_token', data.refresh_token);
    localStorage.setItem('bb_user',          JSON.stringify(data.user));
    if (data.business) {
      localStorage.setItem('bb_business', JSON.stringify(data.business));
    }
  },

  clear() {
    ['bb_access_token', 'bb_refresh_token', 'bb_user', 'bb_business'].forEach(k => localStorage.removeItem(k));
  },

  isLoggedIn()  { return !!this.getToken(); },
  isAdmin()     { return this.getUser()?.role === 'admin'; },
  isBuyer()     { return this.getUser()?.role === 'buyer'; },

  requireAuth(redirectTo = '/pages/login.html') {
    if (!this.isLoggedIn()) {
      window.location.href = redirectTo;
      return false;
    }
    return true;
  },

  requireAdmin() {
    if (!this.isAdmin()) {
      window.location.href = '/pages/catalog.html';
      return false;
    }
    return true;
  },

  async logout() {
    this.clear();
    window.location.href = '/index.html';
  },
};

// ── HTTP Client ────────────────────────────────────────────
const API = {
  async _request(method, path, body = null, retried = false) {
    const headers = { 'Content-Type': 'application/json' };
    const token = Auth.getToken();
    if (token) headers['Authorization'] = `Bearer ${token}`;

    const opts = { method, headers };
    if (body) opts.body = JSON.stringify(body);

    let res;
    try {
      res = await fetch(`${API_BASE}${path}`, opts);
    } catch (err) {
      throw new Error('Network error - please check your connection');
    }

    // Auto-refresh token on 401
    if (res.status === 401 && !retried) {
      const refreshed = await this._refreshToken();
      if (refreshed) return this._request(method, path, body, true);
      Auth.clear();
      window.location.href = '/pages/login.html';
      return;
    }

    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
    return data;
  },

  async _refreshToken() {
    const refresh = Auth.getRefreshToken();
    if (!refresh) return false;
    try {
      const res = await fetch(`${API_BASE}/auth/refresh`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${refresh}`,
        },
      });
      if (!res.ok) return false;
      const data = await res.json();
      localStorage.setItem('bb_access_token', data.access_token);
      return true;
    } catch { return false; }
  },

  get(path)         { return this._request('GET', path); },
  post(path, body)  { return this._request('POST', path, body); },
  put(path, body)   { return this._request('PUT', path, body); },
  delete(path)      { return this._request('DELETE', path); },
};

// ── Toast Notifications ────────────────────────────────────
const Toast = {
  _container: null,

  _getContainer() {
    if (!this._container) {
      this._container = document.createElement('div');
      this._container.id = 'toast-container';
      document.body.appendChild(this._container);
    }
    return this._container;
  },

  show(message, type = 'info', duration = 4000) {
    const icons = { success: '✅', error: '❌', info: '💡', warning: '⚠️' };
    const toast = document.createElement('div');
    toast.className = `toast toast--${type}`;
    toast.innerHTML = `
      <span>${icons[type] || icons.info}</span>
      <span>${message}</span>
    `;
    this._getContainer().appendChild(toast);
    setTimeout(() => toast.remove(), duration);
  },

  success(msg) { this.show(msg, 'success'); },
  error(msg)   { this.show(msg, 'error', 5000); },
  info(msg)    { this.show(msg, 'info'); },
};

// ── Cart Store ─────────────────────────────────────────────
const CartStore = {
  _items: [],

  async load() {
    if (!Auth.isLoggedIn()) return;
    try {
      const data = await API.get('/cart/');
      this._items = data.items || [];
      this._updateUI();
    } catch { /* silent */ }
  },

  getCount()  { return this._items.length; },
  getTotal()  { return this._items.reduce((s, i) => s + i.subtotal, 0); },

  async add(productId, qty) {
    const data = await API.post('/cart/', { product_id: productId, quantity: qty });
    await this.load();
    Toast.success('Added to cart!');
    return data;
  },

  async remove(itemId) {
    await API.delete(`/cart/${itemId}`);
    await this.load();
    Toast.info('Item removed');
  },

  async clear() {
    await API.delete('/cart/clear');
    this._items = [];
    this._updateUI();
  },

  _updateUI() {
    const el = document.getElementById('cart-count');
    if (el) el.textContent = this._items.length || '';
  },
};

// ── Formatting Helpers ─────────────────────────────────────
const fmt = {
  currency: (n) => '₹' + Number(n).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
  date: (s)     => new Date(s).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }),
  statusBadge: (status) => {
    const map = {
      pending:    'warning',
      confirmed:  'info',
      processing: 'info',
      shipped:    'primary',
      delivered:  'success',
      cancelled:  'danger',
      paid:       'success',
      unpaid:     'warning',
    };
    const cls = map[status] || 'neutral';
    return `<span class="badge badge--${cls}">${status}</span>`;
  },
};

// ── DOM Helpers ────────────────────────────────────────────
const DOM = {
  qs: (sel, ctx = document) => ctx.querySelector(sel),
  qsa: (sel, ctx = document) => [...ctx.querySelectorAll(sel)],

  setLoading(btn, loading) {
    if (loading) {
      btn.dataset.originalText = btn.innerHTML;
      btn.innerHTML = '<span class="spinner"></span>';
      btn.disabled = true;
    } else {
      btn.innerHTML = btn.dataset.originalText || btn.innerHTML;
      btn.disabled = false;
    }
  },

  showError(container, msg) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="empty-state__icon">⚠️</div>
        <div class="empty-state__title">Something went wrong</div>
        <div class="empty-state__text">${msg}</div>
      </div>`;
  },

  showEmpty(container, { icon = '📭', title = 'Nothing here yet', text = '', action = null } = {}) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="empty-state__icon">${icon}</div>
        <div class="empty-state__title">${title}</div>
        ${text ? `<div class="empty-state__text">${text}</div>` : ''}
        ${action ? `<a href="${action.href}" class="btn btn--primary">${action.label}</a>` : ''}
      </div>`;
  },
};

// ── Shared App Init ────────────────────────────────────────
function initAppShell() {
  // Inject user info in topbar
  const user = Auth.getUser();
  if (!user) return;

  const avatarEl = document.getElementById('topbar-avatar');
  const nameEl   = document.getElementById('topbar-name');
  const roleEl   = document.getElementById('topbar-role');

  if (avatarEl) avatarEl.textContent = (user.first_name[0] + user.last_name[0]).toUpperCase();
  if (nameEl)   nameEl.textContent   = `${user.first_name} ${user.last_name}`;
  if (roleEl)   roleEl.textContent   = user.role;

  // Logout
  document.getElementById('logout-btn')?.addEventListener('click', () => Auth.logout());

  // Highlight active nav
  const path = window.location.pathname;
  document.querySelectorAll('.nav-item').forEach(link => {
    if (path.includes(link.getAttribute('href')?.split('/').pop()?.replace('.html', ''))) {
      link.classList.add('active');
    }
  });

  // Load cart count
  CartStore.load();
}

// Auto-init if app shell is on this page
document.addEventListener('DOMContentLoaded', () => {
  if (document.querySelector('.app-shell')) initAppShell();
});

// ── Expose globals ─────────────────────────────────────────
window.API     = API;
window.Auth    = Auth;
window.Toast   = Toast;
window.CartStore = CartStore;
window.fmt     = fmt;
window.DOM     = DOM;
