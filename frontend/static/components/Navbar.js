// Shared across Admin/Staff/User dashboards. Usage inside a
// dashboard's template:
//   <trek-navbar title="Admin Dashboard"></trek-navbar>
// Registered globally in app.js via Vue.component(), so every
// dashboard can use it without importing anything.

const Navbar = {
    props: {
        title: { type: String, required: true }
    },
    data() {
        return { auth: getAuth() };
    },
    template: `
        <nav class="navbar mb-4" style="background-color:#2c6fa8;">
            <div class="container-fluid d-flex justify-content-between align-items-center py-2">
                <div class="text-white">
                    <span class="fw-semibold">{{ title }}</span>
                    <span class="ms-2 small" style="opacity:0.85;">{{ auth.full_name }}</span>
                </div>
                <div class="d-flex align-items-center gap-2">
                    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="1.5">
                        <path d="M3 20 L9 8 L13 15 L16 10 L21 20 Z" stroke-linejoin="round" stroke-linecap="round"/>
                        <circle cx="17" cy="6" r="2" stroke-linecap="round"/>
                    </svg>
                    <span class="text-white fw-bold me-3">TrekMate</span>
                    <button class="btn btn-outline-light btn-sm btn-logout" @click="logout">Logout</button>
                </div>
            </div>
        </nav>
    `,
    methods: {
        logout() {
            clearAuth();
            this.$router.push('/login');
        }
    }
};