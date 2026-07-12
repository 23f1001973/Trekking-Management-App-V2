// This file only sets up routing and mounts the app. Auth helpers live
// in auth.js, and each page/dashboard lives in its own file under
// components/ — all loaded as plain <script> tags before this one,
// in the order listed in index.html, so their names (Login, Register,
// AdminDashboard, etc.) are already available as globals here.

Vue.use(VueRouter);
Vue.component('trek-navbar', Navbar);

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
// directly by typing the URL).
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