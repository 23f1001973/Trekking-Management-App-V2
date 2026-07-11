// Vue 2 requires explicitly installing the router as a plugin before
// using it — Vue.use(VueRouter) below does that.
Vue.use(VueRouter);

const API_BASE = '/api';

// ---------- Auth state, kept in localStorage ----------
// Storing the JWT + role/user info here (not just the raw token) means
// the frontend doesn't need to decode the JWT itself just to know the
// user's role — the backend already told us on login.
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

// ---------- Components ----------

const Login = {
    data() {
        return { email: '', password: '', error: '' };
    },
    template: `
        <div class="container mt-5" style="max-width:400px;">
            <h2>Login</h2>
            <div v-if="error" class="alert alert-danger">{{ error }}</div>
            <form @submit.prevent="submit">
                <div class="mb-3">
                    <label class="form-label">Email</label>
                    <input v-model="email" type="email" class="form-control" required>
                </div>
                <div class="mb-3">
                    <label class="form-label">Password</label>
                    <input v-model="password" type="password" class="form-control" required>
                </div>
                <button class="btn btn-primary w-100" type="submit">Login</button>
            </form>
            <p class="mt-3">
                New trekker? <router-link to="/register">Register here</router-link>
            </p>
        </div>
    `,
    methods: {
        async submit() {
            this.error = '';
            try {
                const resp = await fetch(`${API_BASE}/login`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email: this.email, password: this.password })
                });
                const data = await resp.json();
                if (!resp.ok) {
                    this.error = data.message || 'Login failed';
                    return;
                }
                setAuth(data);
                // Redirect to the correct dashboard based on role
                // returned by the backend.
                if (data.role === 'admin') this.$router.push('/admin');
                else if (data.role === 'staff') this.$router.push('/staff');
                else this.$router.push('/user');
            } catch (e) {
                this.error = 'Could not reach the server. Is the Flask app running?';
            }
        }
    }
};

const Register = {
    data() {
        return {
            username: '', email: '', password: '', full_name: '', phone: '',
            error: '', success: ''
        };
    },
    template: `
        <div class="container mt-5" style="max-width:400px;">
            <h2>Trekker Registration</h2>
            <div v-if="error" class="alert alert-danger">{{ error }}</div>
            <div v-if="success" class="alert alert-success">{{ success }}</div>
            <form @submit.prevent="submit">
                <div class="mb-3">
                    <label class="form-label">Full Name</label>
                    <input v-model="full_name" class="form-control" required>
                </div>
                <div class="mb-3">
                    <label class="form-label">Username</label>
                    <input v-model="username" class="form-control" required>
                </div>
                <div class="mb-3">
                    <label class="form-label">Email</label>
                    <input v-model="email" type="email" class="form-control" required>
                </div>
                <div class="mb-3">
                    <label class="form-label">Phone (optional)</label>
                    <input v-model="phone" class="form-control">
                </div>
                <div class="mb-3">
                    <label class="form-label">Password</label>
                    <input v-model="password" type="password" class="form-control" required>
                </div>
                <button class="btn btn-success w-100" type="submit">Register</button>
            </form>
            <p class="mt-3">
                Already have an account? <router-link to="/login">Login here</router-link>
            </p>
        </div>
    `,
    methods: {
        async submit() {
            this.error = '';
            this.success = '';
            try {
                const resp = await fetch(`${API_BASE}/register`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        username: this.username,
                        email: this.email,
                        password: this.password,
                        full_name: this.full_name,
                        phone: this.phone
                    })
                });
                const data = await resp.json();
                if (!resp.ok) {
                    this.error = data.message || 'Registration failed';
                    return;
                }
                this.success = data.message + ' Redirecting to login...';
                setTimeout(() => this.$router.push('/login'), 1500);
            } catch (e) {
                this.error = 'Could not reach the server. Is the Flask app running?';
            }
        }
    }
};

// Placeholder dashboards — real dashboard content is built in later
// milestones (Admin/Staff/User dashboards). For now these just prove
// the role-based redirect + route guard works end-to-end.
function makeDashboard(title) {
    return {
        data() { return { auth: getAuth() }; },
        template: `
            <div class="container mt-5">
                <h2>${title}</h2>
                <p>Logged in as: {{ auth.full_name }} ({{ auth.role }})</p>
                <button class="btn btn-outline-danger" @click="logout">Logout</button>
            </div>
        `,
        methods: {
            logout() { clearAuth(); this.$router.push('/login'); }
        }
    };
}

const AdminDashboard = makeDashboard('Admin Dashboard');
const StaffDashboard = makeDashboard('Trek Staff Dashboard');
const UserDashboard = makeDashboard('Trekker Dashboard');

// ---------- Router ----------
const routes = [
    { path: '/', redirect: '/login' },
    { path: '/login', component: Login },
    { path: '/register', component: Register },
    { path: '/admin', component: AdminDashboard, meta: { role: 'admin' } },
    { path: '/staff', component: StaffDashboard, meta: { role: 'staff' } },
    { path: '/user', component: UserDashboard, meta: { role: 'user' } },
];

const router = new VueRouter({
    mode: 'history',
    routes
});

// Route guard: block access to a dashboard if not logged in, or if
// logged in as the wrong role (e.g. a trekker trying to open /admin
// directly by typing the URL). Same beforeEach API in Vue Router 3
// as in later versions.
router.beforeEach((to, from, next) => {
    const auth = getAuth();
    if (to.meta.role) {
        if (!auth || !auth.token) {
            next('/login');
        } else if (auth.role !== to.meta.role) {
            next(`/${auth.role}`);
        } else {
            next();
        }
    } else {
        next();
    }
});

new Vue({
    router
}).$mount('#app');