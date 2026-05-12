import { defineStore } from 'pinia'
import { ref } from 'vue'
import containerApi from '@/api/container'

export const useContainerStore = defineStore('container', () => {
  const containers = ref([])
  const currentContainer = ref(null)
  const loading = ref(false)

  async function fetchContainers() {
    loading.value = true
    try {
      const res = await containerApi.list()
      containers.value = res.data
      return res.data
    } finally {
      loading.value = false
    }
  }

  async function fetchContainer(id) {
    const res = await containerApi.get(id)
    currentContainer.value = res.data
    return res.data
  }

  async function create(data) {
    const res = await containerApi.create(data)
    return res.data
  }

  async function start(id, data) {
    const res = await containerApi.start(id, data)
    return res.data
  }

  async function stop(id) {
    const res = await containerApi.stop(id)
    return res.data
  }

  async function switchMode(id, data) {
    const res = await containerApi.switchMode(id, data)
    return res.data
  }

  async function remove(id) {
    await containerApi.delete(id)
  }

  function updateContainerStatus(id, status) {
    const c = containers.value.find((c) => c.id === id)
    if (c) c.status = status
    if (currentContainer.value?.id === id) {
      currentContainer.value.status = status
    }
  }

  function updateContainerField(id, data) {
    const c = containers.value.find((c) => c.id === id)
    if (c) Object.assign(c, data)
    if (currentContainer.value?.id === id) {
      Object.assign(currentContainer.value, data)
    }
  }

  return {
    containers,
    currentContainer,
    loading,
    fetchContainers,
    fetchContainer,
    create,
    start,
    stop,
    switchMode,
    remove,
    updateContainerStatus,
    updateContainerField
  }
})
