const UserDashboard = {
    data() {
        return {
            auth: getAuth(),
            activeTab: 'browse',
            treks: [],
            bookings: [],
            error: '',
            message: '',

            filters: { q: '', difficulty: '', location: '', max_duration: '' },

            profile: null,
            profileForm: { full_name: '', phone: '', password: '' },

            // Dummy payment modal state
            payingBookingId: null,
            payingAmount: 0,
            cardNumber: '',
            cardExpiry: '',
            cardCvv: '',
        };
    },
    template: `
        <div class="container mt-4">
            <div class="d-flex justify-content-between align-items-center mb-3">
                <h2>Trekker Dashboard</h2>
                <div>
                    <span class="me-3">{{ auth.full_name }} (trekker)</span>
                    <button class="btn btn-outline-danger btn-sm" @click="logout">Logout</button>
                </div>
            </div>

            <div v-if="error" class="alert alert-danger">{{ error }}</div>
            <div v-if="message" class="alert alert-success">{{ message }}</div>

            <ul class="nav nav-tabs mb-3">
                <li class="nav-item" v-for="tab in ['browse','history','profile']" :key="tab">
                    <a class="nav-link" :class="{active: activeTab === tab}" href="#" @click.prevent="switchTab(tab)">
                        {{ tab.charAt(0).toUpperCase() + tab.slice(1) }}
                    </a>
                </li>
            </ul>

            <!-- BROWSE / BOOK -->
            <div v-if="activeTab === 'browse'">
                <div class="row g-2 mb-3">
                    <div class="col-md-3"><input v-model="filters.q" @input="loadTreks" placeholder="Search name/location" class="form-control"></div>
                    <div class="col-md-3">
                        <select v-model="filters.difficulty" @change="loadTreks" class="form-control">
                            <option value="">Any difficulty</option>
                            <option value="Easy">Easy</option>
                            <option value="Moderate">Moderate</option>
                            <option value="Hard">Hard</option>
                        </select>
                    </div>
                    <div class="col-md-3"><input v-model="filters.location" @input="loadTreks" placeholder="Location" class="form-control"></div>
                    <div class="col-md-3"><input v-model.number="filters.max_duration" @input="loadTreks" type="number" placeholder="Max duration (days)" class="form-control"></div>
                </div>

                <div class="row g-3">
                    <div class="col-md-4" v-for="t in treks" :key="t.id">
                        <div class="card p-3 h-100">
                            <h5>{{ t.name }}</h5>
                            <p class="mb-1">{{ t.location }} · {{ t.difficulty }} · {{ t.duration_days }} days</p>
                            <p class="mb-1">{{ t.start_date }} to {{ t.end_date }}</p>
                            <p class="mb-1">Slots left: {{ t.available_slots }}</p>
                            <p class="mb-1"><strong>₹{{ t.price }}</strong></p>
                            <p class="small text-muted">{{ t.description }}</p>
                            <button class="btn btn-primary mt-auto" :disabled="t.available_slots <= 0" @click="bookTrek(t.id)">
                                {{ t.available_slots <= 0 ? 'Full' : 'Book Now' }}
                            </button>
                        </div>
                    </div>
                    <p v-if="treks.length === 0">No open treks match your search.</p>
                </div>
            </div>

            <!-- HISTORY -->
            <div v-if="activeTab === 'history'">
                <table class="table table-striped">
                    <thead><tr><th>Trek</th><th>Location</th><th>Dates</th><th>Status</th><th>Payment</th><th>Actions</th></tr></thead>
                    <tbody>
                        <tr v-for="b in bookings" :key="b.id">
                            <td>{{ b.trek_name }}</td>
                            <td>{{ b.location }}</td>
                            <td>{{ b.start_date }} to {{ b.end_date }}</td>
                            <td>{{ b.status }}</td>
                            <td>{{ b.payment_status }} <span v-if="b.payment_status === 'Paid'">(₹{{ b.amount_paid }})</span></td>
                            <td>
                                <button v-if="b.status === 'Booked' && b.payment_status !== 'Paid'"
                                        class="btn btn-sm btn-success me-1" @click="openPayModal(b)">Pay ₹{{ b.price }}</button>
                                <button v-if="b.status === 'Booked'"
                                        class="btn btn-sm btn-outline-danger" @click="cancelBooking(b.id)">Cancel</button>
                            </td>
                        </tr>
                        <tr v-if="bookings.length === 0"><td colspan="6">No bookings yet.</td></tr>
                    </tbody>
                </table>
            </div>

            <!-- PROFILE -->
            <div v-if="activeTab === 'profile' && profile">
                <div class="card p-3" style="max-width:400px;">
                    <p><strong>Username:</strong> {{ profile.username }}</p>
                    <p><strong>Email:</strong> {{ profile.email }}</p>
                    <div class="mb-2">
                        <label class="form-label">Full Name</label>
                        <input v-model="profileForm.full_name" class="form-control">
                    </div>
                    <div class="mb-2">
                        <label class="form-label">Phone</label>
                        <input v-model="profileForm.phone" class="form-control">
                    </div>
                    <div class="mb-2">
                        <label class="form-label">New Password (leave blank to keep current)</label>
                        <input v-model="profileForm.password" type="password" class="form-control">
                    </div>
                    <button class="btn btn-primary" @click="saveProfile">Save Changes</button>
                </div>
            </div>

            <!-- DUMMY PAYMENT MODAL -->
            <div v-if="payingBookingId" class="card p-3 mt-3" style="max-width:400px;">
                <h5>Payment — ₹{{ payingAmount }}</h5>
                <p class="text-muted small">This is a simulated payment for demo purposes. No real card is charged.</p>
                <input v-model="cardNumber" placeholder="Card Number (any digits)" class="form-control mb-2">
                <div class="row g-2">
                    <div class="col-6"><input v-model="cardExpiry" placeholder="MM/YY" class="form-control"></div>
                    <div class="col-6"><input v-model="cardCvv" placeholder="CVV" class="form-control"></div>
                </div>
                <div class="mt-2">
                    <button class="btn btn-success me-2" @click="confirmPayment">Confirm Payment</button>
                    <button class="btn btn-secondary" @click="payingBookingId = null">Cancel</button>
                </div>
            </div>
        </div>
    `,
    mounted() {
        this.loadTreks();
        this.loadBookings();
        this.loadProfile();
    },
    methods: {
        logout() { clearAuth(); this.$router.push('/login'); },
        switchTab(tab) {
            this.activeTab = tab;
            this.error = ''; this.message = '';
            if (tab === 'history') this.loadBookings();
        },

        async loadTreks() {
            const params = new URLSearchParams();
            if (this.filters.q) params.set('q', this.filters.q);
            if (this.filters.difficulty) params.set('difficulty', this.filters.difficulty);
            if (this.filters.location) params.set('location', this.filters.location);
            if (this.filters.max_duration) params.set('max_duration', this.filters.max_duration);
            const r = await apiFetch(`/user/treks?${params.toString()}`);
            this.treks = await r.json();
        },
        async loadBookings() {
            const r = await apiFetch('/user/bookings');
            this.bookings = await r.json();
        },
        async loadProfile() {
            const r = await apiFetch('/user/profile');
            this.profile = await r.json();
            this.profileForm.full_name = this.profile.full_name;
            this.profileForm.phone = this.profile.phone || '';
        },

        async bookTrek(trekId) {
            this.error = ''; this.message = '';
            const r = await apiFetch('/user/bookings', { method: 'POST', body: JSON.stringify({ trek_id: trekId }) });
            const data = await r.json();
            if (!r.ok) { this.error = data.message; return; }
            this.message = data.message;
            this.loadTreks();
        },
        async cancelBooking(bookingId) {
            if (!confirm('Cancel this booking?')) return;
            this.error = ''; this.message = '';
            const r = await apiFetch(`/user/bookings/${bookingId}/cancel`, { method: 'PUT' });
            const data = await r.json();
            if (!r.ok) { this.error = data.message; return; }
            this.message = data.message;
            this.loadBookings();
        },

        openPayModal(booking) {
            this.payingBookingId = booking.id;
            this.payingAmount = booking.price;
            this.cardNumber = ''; this.cardExpiry = ''; this.cardCvv = '';
        },
        async confirmPayment() {
            // Dummy validation only — no real card processing. Just
            // checks something was typed in each field, for realism.
            if (!this.cardNumber || !this.cardExpiry || !this.cardCvv) {
                this.error = 'Please fill in all payment fields (simulated).';
                return;
            }
            const r = await apiFetch(`/user/bookings/${this.payingBookingId}/pay`, { method: 'PUT' });
            const data = await r.json();
            if (!r.ok) { this.error = data.message; return; }
            this.message = data.message;
            this.payingBookingId = null;
            this.loadBookings();
        },

        async saveProfile() {
            this.error = ''; this.message = '';
            const payload = { full_name: this.profileForm.full_name, phone: this.profileForm.phone };
            if (this.profileForm.password) payload.password = this.profileForm.password;
            const r = await apiFetch('/user/profile', { method: 'PUT', body: JSON.stringify(payload) });
            const data = await r.json();
            if (!r.ok) { this.error = data.message; return; }
            this.message = data.message;
            this.profileForm.password = '';
            this.loadProfile();

            // Full name may have changed — keep the header + localStorage in sync.
            const auth = getAuth();
            auth.full_name = this.profileForm.full_name;
            setAuth(auth);
            this.auth = auth;
        },
    }
};