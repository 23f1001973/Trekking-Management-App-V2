const Register = {
    data() {
        return {
            username: '', email: '', password: '', full_name: '', phone: '',
            error: '', success: ''
        };
    },
    template: `
        <div class="d-flex justify-content-center align-items-center min-vh-100 p-4">
            <div class="card p-4 shadow-sm" style="max-width:400px; width:100%; border-radius:1rem;">
                <h2 class="mb-4">Trekker Registration</h2>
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
                <p class="mt-3 mb-0">
                    Already have an account? <router-link to="/login">Login here</router-link>
                </p>
            </div>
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