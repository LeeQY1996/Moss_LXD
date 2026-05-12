import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import serverApi from '@/api/server'
import { sortServers } from '@/utils/sort'

export const useServerStore = defineStore('server', () => {
  const servers = ref([])
  const serverResources = ref({})
  const loading = ref(false)

  const onlineServers = computed(() => sortServers(servers.value.filter((s) => s.status === 'online')))

  function serverById(id) {
    return servers.value.find((s) => s.id === id)
  }

  function getServerResources(id) {
    return serverResources.value[id] || null
  }

  async function fetchServers() {
    loading.value = true
    try {
      const res = await serverApi.list()
      servers.value = sortServers(res.data)
      return res.data
    } finally {
      loading.value = false
    }
  }

  async function fetchServerResources(serverId) {
    const res = await serverApi.resources(serverId)
    serverResources.value[serverId] = res.data
    return res.data
  }

  function updateServerRealtime(serverId, data) {
    if (serverResources.value[serverId]) {
      serverResources.value[serverId].realtime = data.realtime
      if (data.allocated) {
        serverResources.value[serverId].allocated = data.allocated
        serverResources.value[serverId].available = data.available
      }
    }
  }

  return {
    servers,
    serverResources,
    loading,
    onlineServers,
    serverById,
    getServerResources,
    fetchServers,
    fetchServerResources,
    updateServerRealtime
  }
})
