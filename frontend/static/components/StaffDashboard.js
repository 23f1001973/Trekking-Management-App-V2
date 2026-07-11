const StaffDashboard = {
    data() {
        return {
            auth: getAuth(),
            stats: null,
            treks: [],
            error: '',
            message: '',

            editingTrekId: null,
            editForm: { available_slots: 0, status: '' },

            viewingParticipantsTrekId: null,
            participants: [],

            statusOptions: ['Open', 'Closed', 'Ongoing', 'Completed'],
        };
    },
    template: `
        <div class="container mt-4">
            <div class="d-flex justify-content-between align-items-center mb-3">
                <h2>Trek Staff Dashboard</h2>
                <div>
                    <span class="me-3">{{ auth.full_name }} (staff)</span>
                    <button class="btn btn-outline-danger btn-sm" @click="logout">Logout</button>
                </div>
            </div>

            <div v-if="error" class="alert alert-danger">{{ error }}</div>
            <div v-if="message" class="alert alert-success">{{ message }}</div>

            <div class="row g-3 mb-4" v-if="stats">
                <div class="col-md-4"><div class="card p-3"><h6>Assigned Treks</h6><h3>{{ stats.assigned_trek_count }}</h3></div></div>
                <div class="col-md-4"><div class="card p-3"><h6>Registered Trekkers</h6><h3>{{ stats.registered_trekkers_count }}</h3></div></div>
                <div class="col-md-4">
                    <div class="card p-3">
                        <h6>By Status</h6>
                        <div v-for="(count, status) in stats.treks_by_status" :key="status">{{ status }}: {{ count }}</div>
                    </div>
                </div>
            </div>

            <h4>Your Treks</h4>
            <div class="card p-3">
<table class="table table-striped">
                <thead>
                    <tr><th>Name</th><th>Location</th><th>Slots</th><th>Status</th><th>Registered</th><th>Actions</th></tr>
                </thead>
                <tbody>
                    <tr v-for="t in treks" :key="t.id">
                        <td>{{ t.name }}</td>
                        <td>{{ t.location }}</td>
                        <td>{{ t.available_slots }}</td>
                        <td>{{ t.status }}</td>
                        <td>{{ t.registered_count }}</td>
                        <td>
                            <button v-if="t.status !== 'Pending'" class="btn btn-sm btn-outline-primary me-1" @click="openEdit(t)">Edit</button>
                            <span v-else class="text-muted small">Awaiting Admin to publish (Open)</span>
                            <button v-if="t.status !== 'Pending'" class="btn btn-sm btn-outline-secondary" @click="viewParticipants(t.id)">Participants</button>
                        </td>
                    </tr>
                </tbody>
            </table>
                </div>

            <div v-if="editingTrekId" class="card p-3 mb-3">
                <h5>Update Trek</h5>
                <div class="row g-2">
                    <div class="col-md-4">
                        <label class="form-label small">Available Slots</label>
                        <input v-model.number="editForm.available_slots" type="number" min="0" class="form-control">
                    </div>
                    <div class="col-md-4">
                        <label class="form-label small">Status</label>
                        <select v-model="editForm.status" class="form-control">
                            <option v-for="s in statusOptions" :key="s" :value="s">{{ s }}</option>
                        </select>
                        <div class="form-text">
                            Closed: booking stopped, trek not started yet ·
                            Ongoing: trek is currently happening · Completed: trek finished
                        </div>
                    </div>
                </div>
                <div class="mt-2">
                    <button class="btn btn-success me-2" @click="saveEdit">Save</button>
                    <button class="btn btn-secondary" @click="editingTrekId = null">Cancel</button>
                </div>
            </div>

            <div v-if="viewingParticipantsTrekId" class="card p-3">
                <h5>Registered Trekkers</h5>
                <div class="card p-3">
<table class="table table-sm">
                    <thead><tr><th>Name</th><th>Email</th><th>Phone</th><th>Status</th><th>Payment</th></tr></thead>
                    <tbody>
                        <tr v-for="p in participants" :key="p.booking_id">
                            <td>{{ p.full_name }}</td>
                            <td>{{ p.email }}</td>
                            <td>{{ p.phone || '—' }}</td>
                            <td>{{ p.status }}</td>
                            <td>{{ p.payment_status }}</td>
                        </tr>
                        <tr v-if="participants.length === 0"><td colspan="5">No trekkers registered yet.</td></tr>
                    </tbody>
                </table>
                </div>
                <button class="btn btn-secondary btn-sm" @click="viewingParticipantsTrekId = null">Close</button>
            </div>
        </div>
    `,
    mounted() {
        this.loadStats();
        this.loadTreks();
    },
    methods: {
        logout() { clearAuth(); this.$router.push('/login'); },

        async loadStats() {
            const r = await apiFetch('/staff/dashboard');
            this.stats = await r.json();
        },
        async loadTreks() {
            const r = await apiFetch('/staff/treks');
            this.treks = await r.json();
        },
        openEdit(t) {
            this.editingTrekId = t.id;
            this.editForm = { available_slots: t.available_slots, status: t.status };
            this.viewingParticipantsTrekId = null;
        },
        async saveEdit() {
            this.error = ''; this.message = '';
            const r = await apiFetch(`/staff/treks/${this.editingTrekId}`, {
                method: 'PUT', body: JSON.stringify(this.editForm)
            });
            const data = await r.json();
            if (!r.ok) { this.error = data.message; return; }
            this.message = data.message;
            this.editingTrekId = null;
            this.loadTreks();
            this.loadStats();
        },
        async viewParticipants(trekId) {
            this.editingTrekId = null;
            this.viewingParticipantsTrekId = trekId;
            const r = await apiFetch(`/staff/treks/${trekId}/participants`);
            this.participants = await r.json();
        },
    }
};