import { useUserStore } from '@/stores/user'

export function usePermission() {
  const userStore = useUserStore()

  function isAdmin() {
    return userStore.isAdmin
  }

  function hasServerAccess(serverId) {
    return userStore.accessibleServerIds.includes(serverId)
  }

  return { isAdmin, hasServerAccess }
}
