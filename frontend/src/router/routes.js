const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: { public: true }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/RegisterView.vue'),
    meta: { public: true }
  },
  {
    path: '/pending',
    name: 'Pending',
    component: () => import('@/views/auth/PendingView.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/rejected',
    name: 'Rejected',
    component: () => import('@/views/auth/RejectedView.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/setup/password',
    name: 'SetupPassword',
    component: () => import('@/views/auth/SetupPasswordView.vue'),
    meta: { requiresAuth: true, requiresApproved: true }
  },
  {
    path: '/setup/email',
    name: 'SetupEmail',
    component: () => import('@/views/auth/SetupEmailView.vue'),
    meta: { requiresAuth: true, requiresApproved: true }
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    meta: { requiresAuth: true, requiresApproved: true },
    children: [
      {
        path: '',
        name: 'Dashboard',
        component: () => import('@/views/dashboard/DashboardView.vue')
      },
      {
        path: 'servers/:id',
        name: 'ServerDetail',
        component: () => import('@/views/servers/ServerDetailView.vue')
      },
      {
        path: 'containers',
        name: 'ContainerList',
        component: () => import('@/views/containers/ContainerListView.vue')
      },
      {
        path: 'containers/create',
        name: 'ContainerCreate',
        component: () => import('@/views/containers/ContainerCreateView.vue')
      },
      {
        path: 'containers/:id',
        name: 'ContainerDetail',
        component: () => import('@/views/containers/ContainerDetailView.vue')
      },
      {
        path: 'account',
        name: 'Account',
        component: () => import('@/views/account/AccountView.vue')
      },
      {
        path: 'guide',
        name: 'UserGuide',
        component: () => import('@/views/auth/UserGuideView.vue')
      }
    ]
  },
  {
    path: '/admin',
    component: () => import('@/layouts/AdminLayout.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
    children: [
      {
        path: 'users',
        name: 'AdminUsers',
        component: () => import('@/views/admin/UserManagementView.vue')
      },
      {
        path: 'servers',
        name: 'AdminServers',
        component: () => import('@/views/admin/ServerManagementView.vue')
      },
      {
        path: 'containers',
        name: 'AdminContainers',
        component: () => import('@/views/admin/ContainerManagementView.vue')
      },
      {
        path: 'images',
        name: 'AdminImages',
        component: () => import('@/views/admin/ImageTemplateView.vue')
      },
      {
        path: 'config',
        name: 'AdminConfig',
        component: () => import('@/views/admin/SystemConfigView.vue')
      },
      {
        path: 'logs',
        name: 'AdminLogs',
        component: () => import('@/views/admin/OperationLogView.vue')
      },
      {
        path: 'guide',
        name: 'AdminGuide',
        component: () => import('@/views/auth/AdminGuideView.vue')
      }
    ]
  }
]

export default routes
