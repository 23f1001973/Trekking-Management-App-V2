// Shared across all component files (plain <script> tags share the
// same global scope — no import/export needed since there's no build
// step). This file must be loaded before components/*.js and app.js
// in index.html.

const API_BASE = '/api';

function getAuth() {
    const raw = localStorage.getItem('auth');
    return raw ? JSON.parse(raw) : null;
}
function setAuth(data) {
    localStorage.setItem('auth', JSON.stringify(data));
}
function clearAuth() {
    localStorage.removeItem('auth');
}

// Small fetch wrapper that automatically attaches the JWT and handles
// the common case of a 401 (expired/invalid token) by bouncing back
// to login. Every component below uses this instead of raw fetch().
async function apiFetch(path, options = {}) {
    const auth = getAuth();
    const headers = Object.assign(
        { 'Content-Type': 'application/json' },
        options.headers || {},
        auth ? { 'Authorization': `Bearer ${auth.token}` } : {}
    );
    const resp = await fetch(`${API_BASE}${path}`, { ...options, headers });
    if (resp.status === 401) {
        clearAuth();
        window.location.href = '/login';
        throw new Error('Session expired');
    }
    return resp;
}