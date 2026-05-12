import { useUserStore } from '@/stores/user'
import { useWebsocketStore } from '@/stores/websocket'

export function setupRouterGuards(router) {
  router.beforeEach(async (to, from, next) => {
    const userStore = useUserStore()
    const wsStore = useWebsocketStore()

    if (to.meta.public) {
      return next()
    }

    if (to.meta.requiresAuth && !userStore.token) {
      return next('/login')
    }

    if (userStore.token && !userStore.userInfo?.username) {
      try {
        await userStore.fetchUser()
        wsStore.connect(userStore.token)
      } catch {
        userStore.logout()
        return next('/login')
      }
    }

    const status = userStore.userInfo?.status
    const setupRoutes = ['/setup/password', '/setup/email']

    if (status === 'locked' || status === 'disabled') {
      if (!to.meta.public) {
        return next('/login')
      }
      return next()
    }

    if (userStore.userInfo?.must_change_password && to.path !== '/setup/password') {
      return next('/setup/password')
    }

    if (userStore.userInfo?.must_set_email && to.path !== '/setup/email') {
      return next('/setup/email')
    }

    if (userStore.userInfo?.status === 'pending' && to.path !== '/pending') {
      return next('/pending')
    }

    if (userStore.userInfo?.status === 'rejected' && to.path !== '/rejected') {
      return next('/rejected')
    }

    if (to.meta.requiresAdmin && userStore.userInfo?.role !== 'admin') {
      return next('/')
    }

    if (to.meta.requiresApproved && userStore.userInfo?.status !== 'approved') {
      return next('/')
    }

    next()
  })

  router.afterEach(() => {
    const userStore = useUserStore()
    const status = userStore.userInfo?.status
    if (status === 'locked' || status === 'disabled') {
      if (router.currentRoute.value.path !== '/login') {
        userStore.logout()
        router.push('/login')
      }
    }
  })
}
