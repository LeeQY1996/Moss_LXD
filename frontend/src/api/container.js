import api from './index'

const containerService = {
  create(data) {
    return api.post('/containers', data)
  },
  list() {
    return api.get('/containers')
  },
  get(id) {
    return api.get(`/containers/${id}`)
  },
  start(id, data) {
    return api.post(`/containers/${id}/start`, data)
  },
  stop(id) {
    return api.post(`/containers/${id}/stop`)
  },
  restart(id, data) {
    return api.post(`/containers/${id}/restart`, data)
  },
  switchMode(id, data) {
    return api.post(`/containers/${id}/switch-mode`, data)
  },
  delete(id) {
    return api.delete(`/containers/${id}`)
  },
  adjustResources(id, data) {
    return api.patch(`/containers/${id}/resources`, data)
  },
  copy(id, data) {
    return api.post(`/containers/${id}/copy`, data)
  },
  migrate(id, data) {
    return api.post(`/containers/${id}/migrate`, data)
  },
  getMyLogs(params) {
    return api.get('/containers/logs', { params })
  }
}

export const createContainer = (data) => containerService.create(data)
export const listContainers = () => containerService.list()
export const getContainer = (id) => containerService.get(id)
export const startContainer = (id, data) => containerService.start(id, data)
export const stopContainer = (id) => containerService.stop(id)
export const restartContainer = (id, data) => containerService.restart(id, data)
export const switchContainerMode = (id, data) => containerService.switchMode(id, data)
export const deleteContainer = (id) => containerService.delete(id)
export const adjustContainerResources = (id, data) => containerService.adjustResources(id, data)
export const copyContainer = (id, data) => containerService.copy(id, data)
export const migrateContainer = (id, data) => containerService.migrate(id, data)
export const getMyLogs = (params) => containerService.getMyLogs(params)

export default containerService
