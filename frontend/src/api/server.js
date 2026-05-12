import api from './index'

export default {
  list() {
    return api.get('/servers')
  },
  resources(serverId) {
    return api.get(`/servers/${serverId}/resources`)
  },
  imageTemplates(serverId = null) {
    const params = serverId ? { server_id: serverId } : {}
    return api.get('/servers/image-templates', { params })
  },
  history(serverId, minutes = 60) {
    return api.get(`/servers/${serverId}/history`, { params: { minutes } })
  },
  containerHistory(serverId, minutes = 60) {
    return api.get(`/servers/${serverId}/container-history`, { params: { minutes } })
  }
}
