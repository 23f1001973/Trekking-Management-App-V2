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
                if (data.role === 'admin') this.$router.push('/admin');
                else if (data.role === 'staff') this.$router.push('/staff');
                else this.$router.push('/user');
            } catch (e) {
                this.error = 'Could not reach the server. Is the Flask app running?';
            }
        }
    }
};