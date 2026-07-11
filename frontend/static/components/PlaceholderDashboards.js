// Placeholder dashboards — real content is built in later milestones
// (Milestone 4: Staff Dashboard, Milestone 5: User Dashboard). For now
// these just prove the role-based redirect + route guard works.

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

const StaffDashboard = makeDashboard('Trek Staff Dashboard');
const UserDashboard = makeDashboard('Trekker Dashboard');