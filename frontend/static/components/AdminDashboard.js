const AdminDashboard = {
    created() {
        // Chart.js instances live here, NOT in data() — Vue's
        // reactivity system wrapping a Chart.js object causes issues,
        // so these are kept as plain, unobserved properties instead.
        this.charts = {};
    },
    data() {
        return {
            auth: getAuth(),
            activeTab: 'overview',
            stats: null,
            treks: [],
            staff: [],
            users: [],
            bookings: [],
            trekSearch: '',
            staffSearch: '',
            userSearch: '',
            error: '',
            message: '',

            // Trek create/edit form state
            showTrekForm: false,
            editingTrekId: null,
            trekForm: this.emptyTrekForm(),

            // Staff create form state
            showStaffForm: false,
            staffForm: this.emptyStaffForm(),

            // Assign-staff modal state
            assigningTrekId: null,
            assignStaffId: '',

            // Background job trigger state
            jobBusy: false,
            reportYear: new Date().getFullYear(),
            reportMonth: new Date().getMonth() + 1, // JS months are 0-indexed
        };
    },
    template: `
        <div>
            <trek-navbar title="Admin Dashboard"></trek-navbar>
            <div class="container-fluid mt-4">

            <div v-if="error" class="alert alert-danger alert-dismissible">
                {{ error }}
                <button type="button" class="btn-close" @click="error = ''"></button>
            </div>
            <div v-if="message" class="alert alert-success alert-dismissible">
                {{ message }}
                <button type="button" class="btn-close" @click="message = ''"></button>
            </div>

            <ul class="nav nav-tabs mb-3">
                <li class="nav-item" v-for="tab in ['overview','treks','staff','users','bookings']" :key="tab">
                    <a class="nav-link" :class="{active: activeTab === tab}" href="#" @click.prevent="switchTab(tab)">
                        {{ tab.charAt(0).toUpperCase() + tab.slice(1) }}
                    </a>
                </li>
            </ul>

            <!-- OVERVIEW -->
            <div v-if="activeTab === 'overview' && stats">
                <div class="row g-3">
                    <div class="col-md-3"><div class="card stat-card p-3 h-100"><h6>Total Treks</h6><h3>{{ stats.total_treks }}</h3></div></div>
                    <div class="col-md-3"><div class="card stat-card p-3 h-100"><h6>Total Trekkers</h6><h3>{{ stats.total_users }}</h3></div></div>
                    <div class="col-md-3"><div class="card stat-card p-3 h-100"><h6>Total Staff</h6><h3>{{ stats.total_staff }}</h3></div></div>
                    <div class="col-md-3"><div class="card stat-card p-3 h-100"><h6>Total Bookings</h6><h3>{{ stats.total_bookings }}</h3></div></div>
                </div>
                <div class="row g-3 mt-1">
                    <div class="col-md-4"><div class="card stat-card p-3 h-100"><h6>Total Revenue</h6><h4>₹{{ stats.total_revenue.toFixed(2) }}</h4></div></div>
                    <div class="col-md-4">
                        <div class="card p-3 h-100">
                            <h6>Treks by Status</h6>
                            <div v-for="(count, status) in stats.treks_by_status" :key="status">{{ status }}: {{ count }}</div>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="card p-3 h-100">
                            <h6>Bookings by Status</h6>
                            <div v-for="(count, status) in stats.bookings_by_status" :key="status">{{ status }}: {{ count }}</div>
                        </div>
                    </div>
                </div>

                <!-- Charts -->
                <div class="row g-3 mt-1">
                    <div class="col-md-6">
                        <div class="card p-3 h-100">
                            <h6>Most Popular Treks</h6>
                            <canvas ref="popularChart" height="180"></canvas>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="card p-3 h-100">
                            <h6>Top Earning Treks</h6>
                            <canvas ref="earningChart" height="180"></canvas>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="card p-3 h-100">
                            <h6>Bookings by Difficulty</h6>
                            <canvas ref="difficultyChart" height="180"></canvas>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="card p-3 h-100">
                            <h6>Bookings by Month</h6>
                            <canvas ref="monthChart" height="180"></canvas>
                        </div>
                    </div>
                </div>

                <div class="card p-2 mt-3">
                    <div class="d-flex align-items-center flex-wrap gap-2">
                        <small class="text-muted me-2">Jobs:</small>
                        <button class="btn btn-outline-primary btn-sm" :disabled="jobBusy" @click="triggerDailyReminders">
                            Daily Reminders
                        </button>
                        <select v-model.number="reportMonth" class="form-select form-select-sm" style="width:auto;">
                            <option v-for="m in 12" :key="m" :value="m">{{ m }}</option>
                        </select>
                        <input v-model.number="reportYear" type="number" class="form-control form-control-sm" style="width:80px;">
                        <button class="btn btn-outline-primary btn-sm" :disabled="jobBusy" @click="triggerMonthlyReport">
                            Monthly Report
                        </button>
                        <small class="text-muted ms-2">→ <a href="http://localhost:8025" target="_blank">MailHog</a></small>
                    </div>
                </div>
            </div>

            <!-- TREKS -->
            <div v-if="activeTab === 'treks'">
                <div class="d-flex justify-content-between mb-2">
                    <input v-model="trekSearch" @input="loadTreks" placeholder="Search by name/location" class="form-control w-25">
                    <button class="btn btn-primary" @click="openNewTrekForm">+ New Trek</button>
                </div>

                <div v-if="showTrekForm" class="card p-3 mb-3">
                    <h5>{{ editingTrekId ? 'Edit Trek' : 'New Trek' }}</h5>
                    <div class="row g-2">
                        <div class="col-md-4">
                            <label class="form-label small">Name</label>
                            <input v-model="trekForm.name" placeholder="e.g. Everest Base Camp" class="form-control">
                        </div>
                        <div class="col-md-4">
                            <label class="form-label small">Location</label>
                            <input v-model="trekForm.location" placeholder="e.g. Nepal" class="form-control">
                        </div>
                        <div class="col-md-4">
                            <label class="form-label small">Difficulty</label>
                            <select v-model="trekForm.difficulty" class="form-control">
                                <option value="Easy">Easy</option>
                                <option value="Moderate">Moderate</option>
                                <option value="Hard">Hard</option>
                            </select>
                        </div>
                        <div class="col-md-3">
                            <label class="form-label small">Duration (days)</label>
                            <input v-model.number="trekForm.duration_days" type="number" min="1" placeholder="e.g. 5" class="form-control">
                        </div>
                        <div class="col-md-3">
                            <label class="form-label small">Available Slots</label>
                            <input v-model.number="trekForm.available_slots" type="number" min="0" placeholder="e.g. 10" class="form-control">
                        </div>
                        <div class="col-md-3">
                            <label class="form-label small">Price (₹)</label>
                            <input v-model.number="trekForm.price" type="number" min="0" placeholder="e.g. 15000" class="form-control">
                        </div>
                        <div class="col-md-3">
                            <label class="form-label small">Status</label>
                            <select v-model="trekForm.status" class="form-control">
                                <option v-for="s in ['Pending','Open','Closed','Ongoing','Completed']" :key="s" :value="s">{{ s }}</option>
                            </select>
                            <div class="form-text">
                                Pending: not visible to trekkers yet · Open: bookable ·
                                Closed: booking stopped, trek not started · Ongoing: trek in progress · Completed: trek finished
                            </div>
                        </div>
                        <div class="col-md-3"><label class="form-label small">Start Date</label><input v-model="trekForm.start_date" type="date" class="form-control"></div>
                        <div class="col-md-3"><label class="form-label small">End Date</label><input v-model="trekForm.end_date" type="date" class="form-control"></div>
                        <div class="col-md-6">
                            <label class="form-label small">Description</label>
                            <textarea v-model="trekForm.description" placeholder="Optional details about the trek" class="form-control"></textarea>
                        </div>
                    </div>
                    <div class="mt-2">
                        <button class="btn btn-success me-2" @click="saveTrek">Save</button>
                        <button class="btn btn-secondary" @click="showTrekForm = false">Cancel</button>
                    </div>
                </div>

                <div v-if="assigningTrekId" class="card p-3 mb-3">
                    <h5>Assign Staff</h5>
                    <select v-model.number="assignStaffId" class="form-control mb-2">
                        <option disabled value="">Select staff</option>
                        <option v-for="s in staff" :key="s.id" :value="s.id">{{ s.full_name }}</option>
                    </select>
                    <button class="btn btn-success me-2" @click="confirmAssignStaff">Assign</button>
                    <button class="btn btn-secondary" @click="assigningTrekId = null">Cancel</button>
                </div>

                <div class="card p-3">
<table class="table table-striped">
                    <thead>
                        <tr><th>Name</th><th>Location</th><th>Difficulty</th><th>Slots</th><th>Status</th><th>Staff</th><th>Price</th><th>Actions</th></tr>
                    </thead>
                    <tbody>
                        <tr v-for="t in treks" :key="t.id">
                            <td>{{ t.name }}</td>
                            <td>{{ t.location }}</td>
                            <td>{{ t.difficulty }}</td>
                            <td>{{ t.available_slots }}</td>
                            <td>{{ t.status }}</td>
                            <td>{{ t.assigned_staff_name || '—' }}</td>
                            <td>₹{{ t.price }}</td>
                            <td>
                                <button class="btn btn-sm btn-outline-primary me-1" @click="openEditTrekForm(t)">Edit</button>
                                <button class="btn btn-sm btn-outline-secondary me-1" @click="assigningTrekId = t.id">Assign</button>
                                <button class="btn btn-sm btn-outline-danger" @click="removeTrek(t.id)">Delete</button>
                            </td>
                        </tr>
                    </tbody>
                </table>
                </div>
            </div>

            <!-- STAFF -->
            <div v-if="activeTab === 'staff'">
                <div class="d-flex justify-content-between mb-2">
                    <input v-model="staffSearch" @input="loadStaff" placeholder="Search staff" class="form-control w-25">
                    <button class="btn btn-primary" @click="showStaffForm = !showStaffForm">+ New Staff</button>
                </div>

                <div v-if="showStaffForm" class="card p-3 mb-3">
                    <h5>New Staff Account</h5>
                    <div class="row g-2">
                        <div class="col-md-4"><input v-model="staffForm.full_name" placeholder="Full Name" class="form-control"></div>
                        <div class="col-md-4"><input v-model="staffForm.username" placeholder="Username" class="form-control"></div>
                        <div class="col-md-4"><input v-model="staffForm.email" type="email" placeholder="Email" class="form-control"></div>
                        <div class="col-md-4"><input v-model="staffForm.password" type="password" placeholder="Password" class="form-control"></div>
                        <div class="col-md-4"><input v-model="staffForm.contact_details" placeholder="Contact Details" class="form-control"></div>
                    </div>
                    <div class="mt-2">
                        <button class="btn btn-success me-2" @click="saveStaff">Create</button>
                        <button class="btn btn-secondary" @click="showStaffForm = false">Cancel</button>
                    </div>
                </div>

                <div class="card p-3">
<table class="table table-striped">
                    <thead><tr><th>Name</th><th>Username</th><th>Email</th><th>Contact</th><th>Status</th><th>Active</th><th>Actions</th></tr></thead>
                    <tbody>
                        <tr v-for="s in staff" :key="s.id">
                            <td>{{ s.full_name }}</td>
                            <td>{{ s.username }}</td>
                            <td>{{ s.email }}</td>
                            <td>{{ s.contact_details }}</td>
                            <td>{{ s.status }}</td>
                            <td>{{ s.is_active ? 'Active' : 'Deactivated' }}</td>
                            <td><button class="btn btn-sm btn-outline-warning" @click="toggleActive(s.id)">{{ s.is_active ? 'Deactivate' : 'Reactivate' }}</button></td>
                        </tr>
                    </tbody>
                </table>
                </div>
            </div>

            <!-- USERS -->
            <div v-if="activeTab === 'users'">
                <input v-model="userSearch" @input="loadUsers" placeholder="Search trekkers" class="form-control w-25 mb-2">
                <div class="card p-3">
<table class="table table-striped">
                    <thead><tr><th>Name</th><th>Username</th><th>Email</th><th>Phone</th><th>Active</th><th>Actions</th></tr></thead>
                    <tbody>
                        <tr v-for="u in users" :key="u.id">
                            <td>{{ u.full_name }}</td>
                            <td>{{ u.username }}</td>
                            <td>{{ u.email }}</td>
                            <td>{{ u.phone || '—' }}</td>
                            <td>{{ u.is_active ? 'Active' : 'Deactivated' }}</td>
                            <td><button class="btn btn-sm btn-outline-warning" @click="toggleActive(u.id)">{{ u.is_active ? 'Deactivate' : 'Reactivate' }}</button></td>
                        </tr>
                    </tbody>
                </table>
                </div>
            </div>

            <!-- BOOKINGS -->
            <div v-if="activeTab === 'bookings'">
                <div class="card p-3">
<table class="table table-striped">
                    <thead><tr><th>Trekker</th><th>Trek</th><th>Status</th><th>Payment</th><th>Amount</th><th>Date</th></tr></thead>
                    <tbody>
                        <tr v-for="b in bookings" :key="b.id">
                            <td>{{ b.user_name }}</td>
                            <td>{{ b.trek_name }}</td>
                            <td>{{ b.status }}</td>
                            <td>{{ b.payment_status }}</td>
                            <td>₹{{ b.amount_paid }}</td>
                            <td>{{ b.booking_date.split('T')[0] }}</td>
                        </tr>
                    </tbody>
                </table>
                </div>
            </div>
            </div>
        </div>
    `,
    mounted() {
        this.loadStats();
        this.loadTreks();
        this.loadStaff();
        this.loadUsers();
        this.loadBookings();
    },
    methods: {
        emptyTrekForm() {
            return {
                name: '', location: '', difficulty: 'Easy', duration_days: null,
                available_slots: null, price: null, status: 'Pending',
                start_date: '', end_date: '', description: ''
            };
        },
        emptyStaffForm() {
            return { full_name: '', username: '', email: '', password: '', contact_details: '' };
        },
        switchTab(tab) {
            this.activeTab = tab;
            this.error = '';
            this.message = '';
            if (tab === 'overview') {
                this.$nextTick(() => this.renderCharts());
            }
        },

        async loadStats() {
            const r = await apiFetch('/admin/dashboard');
            this.stats = await r.json();
            if (this.activeTab === 'overview') {
                this.$nextTick(() => this.renderCharts());
            }
        },
        async loadTreks() {
            const q = this.trekSearch ? `?q=${encodeURIComponent(this.trekSearch)}` : '';
            const r = await apiFetch(`/admin/treks${q}`);
            this.treks = await r.json();
        },
        async loadStaff() {
            const q = this.staffSearch ? `?q=${encodeURIComponent(this.staffSearch)}` : '';
            const r = await apiFetch(`/admin/staff${q}`);
            this.staff = await r.json();
        },
        async loadUsers() {
            const q = this.userSearch ? `?q=${encodeURIComponent(this.userSearch)}` : '';
            const r = await apiFetch(`/admin/users${q}`);
            this.users = await r.json();
        },
        async loadBookings() {
            const r = await apiFetch('/admin/bookings');
            this.bookings = await r.json();
        },

        openNewTrekForm() {
            this.editingTrekId = null;
            this.trekForm = this.emptyTrekForm();
            this.showTrekForm = true;
        },
        openEditTrekForm(t) {
            this.editingTrekId = t.id;
            this.trekForm = {
                name: t.name, location: t.location, difficulty: t.difficulty,
                duration_days: t.duration_days, available_slots: t.available_slots,
                price: t.price, status: t.status,
                start_date: t.start_date, end_date: t.end_date, description: t.description || ''
            };
            this.showTrekForm = true;
        },
        async saveTrek() {
            this.error = ''; this.message = '';
            const method = this.editingTrekId ? 'PUT' : 'POST';
            const path = this.editingTrekId ? `/admin/treks/${this.editingTrekId}` : '/admin/treks';
            const r = await apiFetch(path, { method, body: JSON.stringify(this.trekForm) });
            const data = await r.json();
            if (!r.ok) { this.error = data.message; return; }
            this.message = data.message;
            this.showTrekForm = false;
            this.loadTreks();
            this.loadStats();
        },
        async removeTrek(id) {
            if (!confirm('Delete this trek?')) return;
            const r = await apiFetch(`/admin/treks/${id}`, { method: 'DELETE' });
            const data = await r.json();
            this.message = data.message;
            this.loadTreks();
            this.loadStats();
        },
        async confirmAssignStaff() {
            if (!this.assignStaffId) return;
            const r = await apiFetch(`/admin/treks/${this.assigningTrekId}/assign-staff`, {
                method: 'PUT', body: JSON.stringify({ staff_id: this.assignStaffId })
            });
            const data = await r.json();
            if (!r.ok) { this.error = data.message; return; }
            this.message = data.message;
            this.assigningTrekId = null;
            this.assignStaffId = '';
            this.loadTreks();
        },
        async saveStaff() {
            this.error = ''; this.message = '';
            const r = await apiFetch('/admin/staff', { method: 'POST', body: JSON.stringify(this.staffForm) });
            const data = await r.json();
            if (!r.ok) { this.error = data.message; return; }
            this.message = data.message;
            this.showStaffForm = false;
            this.staffForm = this.emptyStaffForm();
            this.loadStaff();
            this.loadStats();
        },
        async toggleActive(userId) {
            const r = await apiFetch(`/admin/users/${userId}/toggle-active`, { method: 'PUT' });
            const data = await r.json();
            if (!r.ok) { this.error = data.message; return; }
            this.loadStaff();
            this.loadUsers();
        },

        async triggerDailyReminders() {
            this.error = ''; this.message = '';
            this.jobBusy = true;
            try {
                const r = await apiFetch('/admin/jobs/trigger-daily-reminders', { method: 'POST' });
                const data = await r.json();
                if (!r.ok) { this.error = data.message; return; }
                this.message = `${data.message} — check MailHog (localhost:8025) shortly.`;
            } finally {
                this.jobBusy = false;
            }
        },
        async triggerMonthlyReport() {
            this.error = ''; this.message = '';
            this.jobBusy = true;
            try {
                const r = await apiFetch(`/admin/jobs/trigger-monthly-report?year=${this.reportYear}&month=${this.reportMonth}`, { method: 'POST' });
                const data = await r.json();
                if (!r.ok) { this.error = data.message; return; }
                this.message = `${data.message} — check MailHog (localhost:8025) shortly.`;
            } finally {
                this.jobBusy = false;
            }
        },

        renderCharts() {
            if (!this.stats || !this.$refs.popularChart) return;

            // Destroy any previous instance on each canvas first — without
            // this, calling `new Chart(...)` on a canvas that's already
            // rendering a chart throws "Canvas is already in use".
            Object.values(this.charts).forEach(c => c && c.destroy());

            const palette = ['#2c6fa8', '#5b9bd5', '#8fc1e3', '#bcdcf0', '#dceaf5'];

            this.charts.popular = new Chart(this.$refs.popularChart, {
                type: 'bar',
                data: {
                    labels: this.stats.popular_treks.map(t => t.name),
                    datasets: [{ label: 'Bookings', data: this.stats.popular_treks.map(t => t.count), backgroundColor: palette }]
                },
                options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } } } }
            });

            this.charts.earning = new Chart(this.$refs.earningChart, {
                type: 'bar',
                data: {
                    labels: this.stats.top_earning_treks.map(t => t.name),
                    datasets: [{ label: 'Revenue (₹)', data: this.stats.top_earning_treks.map(t => t.total), backgroundColor: palette }]
                },
                options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
            });

            this.charts.difficulty = new Chart(this.$refs.difficultyChart, {
                type: 'pie',
                data: {
                    labels: Object.keys(this.stats.difficulty_breakdown),
                    datasets: [{ data: Object.values(this.stats.difficulty_breakdown), backgroundColor: ['#8fc1e3', '#5b9bd5', '#2c6fa8'] }]
                }
            });

            this.charts.month = new Chart(this.$refs.monthChart, {
                type: 'bar',
                data: {
                    labels: Object.keys(this.stats.bookings_by_month),
                    datasets: [{ label: 'Bookings', data: Object.values(this.stats.bookings_by_month), backgroundColor: '#5b9bd5' }]
                },
                options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } } } }
            });
        },
    }
};