import { createRouter, createWebHashHistory } from 'vue-router'
import routes from './routes'
import { setupRouterGuards } from './guards'

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

setupRouterGuards(router)

export default router
