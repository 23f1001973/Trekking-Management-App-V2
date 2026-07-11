// Placeholder dashboard — real content comes in Milestone 5 (User
// Dashboard). StaffDashboard now has its own real implementation in
// components/StaffDashboard.js.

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

const UserDashboard = makeDashboard('Trekker Dashboard');