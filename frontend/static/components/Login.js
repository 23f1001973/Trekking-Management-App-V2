const Login = {
    data() {
        return { email: '', password: '', error: '' };
    },
    template: `
        <div class="row g-0 min-vh-100 align-items-center"
             style="background: linear-gradient(rgba(234,244,251,0.55), rgba(234,244,251,0.55)),
                    url('/static/images/login-bg.jpg') center center / cover no-repeat;">
            <!-- Left: branding text -->
            <div class="col-md-6 d-flex flex-column justify-content-center align-items-center text-center p-5">
                <p class="text-uppercase small fw-semibold mb-1" style="color:#2c6fa8; letter-spacing:1px;">Welcome to</p>
                <svg width="72" height="72" viewBox="0 0 24 24" fill="none" stroke="#2c6fa8" stroke-width="1.5" class="mb-3">
                    <path d="M3 20 L9 8 L13 15 L16 10 L21 20 Z" stroke-linejoin="round" stroke-linecap="round"/>
                    <circle cx="17" cy="6" r="2" stroke-linecap="round"/>
                </svg>
                <h1 class="fw-bold" style="color:#2c6fa8;">TrekMate</h1>
                <p class="fs-5 text-muted mb-4">Plan. Trek. Explore.</p>

                <div class="text-start" style="max-width:380px;">
                    <p class="mb-2"><strong>Trekkers</strong> — browse open treks, book your spot, and track your trekking history.</p>
                    <p class="mb-2"><strong>Trek Staff</strong> — manage the treks assigned to you and your registered participants.</p>
                    <p class="mb-0"><strong>Admin</strong> — oversee treks, staff, trekkers, bookings, and reports across the app.</p>
                </div>
            </div>

            <!-- Right: login form, in a white rounded card floating on the background -->
            <div class="col-md-6 d-flex justify-content-center align-items-center p-4">
                <div class="card p-4 shadow" style="max-width:380px; width:100%; border-radius:1rem;">
                    <h2 class="mb-4">Login</h2>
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
                    <p class="mt-3 mb-0">
                        New trekker? <router-link to="/register">Register here</router-link>
                    </p>
                </div>
            </div>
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
                if (data.role === 'admin') this.$router.push('/admin');
                else if (data.role === 'staff') this.$router.push('/staff');
                else this.$router.push('/user');
            } catch (e) {
                this.error = 'Could not reach the server. Is the Flask app running?';
            }
        }
    }
};