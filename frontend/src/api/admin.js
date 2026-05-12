import api from './index'

const adminService = {
  getUsers(params) {
    return api.get('/admin/users', { params })
  },
  approveUser(id, data) {
    return api.put(`/admin/users/${id}/approve`, data)
  },
  rejectUser(id, data) {
    return api.put(`/admin/users/${id}/reject`, data)
  },
  disableUser(id) {
    return api.put(`/admin/users/${id}/disable`)
  },
  enableUser(id) {
    return api.put(`/admin/users/${id}/enable`)
  },
  deleteUser(id, deleteContainers = false) {
    return api.delete(`/admin/users/${id}`, { params: { delete_containers: deleteContainers } })
  },
  updateUser(id, data) {
    return api.put(`/admin/users/${id}`, data)
  },
  createUser(data) {
    return api.post('/admin/users', data)
  },
  resetPassword(id, data) {
    return api.put(`/admin/users/${id}/reset-password`, data)
  },
  getServers(params) {
    return api.get('/admin/servers', { params })
  },
  createServer(data) {
    return api.post('/admin/servers', data)
  },
  updateServer(id, data) {
    return api.put(`/admin/servers/${id}`, data)
  },
  deleteServer(id) {
    return api.delete(`/admin/servers/${id}`)
  },
  updateServerStatus(id, data) {
    return api.put(`/admin/servers/${id}/status`, data)
  },
  getAdminContainers(params) {
    return api.get('/admin/containers', { params })
  },
  forceStopContainer(id) {
    return api.post(`/admin/containers/${id}/force-stop`)
  },
  forceDeleteContainer(id) {
    return api.delete(`/admin/containers/${id}`)
  },
  getImageTemplates() {
    return api.get('/admin/image-templates')
  },
  createImageTemplate(data) {
    return api.post('/admin/image-templates', data)
  },
  updateImageTemplate(id, data) {
    return api.put(`/admin/image-templates/${id}`, data)
  },
  deleteImageTemplate(id) {
    return api.delete(`/admin/image-templates/${id}`)
  },
  syncImages() {
    return api.post('/admin/sync-images')
  },
  getOperationLogs(params) {
    return api.get('/admin/logs', { params })
  },
  getSystemConfig() {
    return api.get('/admin/configs')
  },
  updateSystemConfig(data) {
    return api.put('/admin/configs', data)
  }
}

export const getUsers = (params) => adminService.getUsers(params)
export const approveUser = (id, data) => adminService.approveUser(id, data)
export const rejectUser = (id, data) => adminService.rejectUser(id, data)
export const disableUser = (id) => adminService.disableUser(id)
export const enableUser = (id) => adminService.enableUser(id)
export const deleteUser = (id, dc) => adminService.deleteUser(id, dc)
export const updateUser = (id, data) => adminService.updateUser(id, data)
export const createUser = (data) => adminService.createUser(data)
export const resetPassword = (id, data) => adminService.resetPassword(id, data)
export const getServers = (params) => adminService.getServers(params)
export const createServer = (data) => adminService.createServer(data)
export const updateServer = (id, data) => adminService.updateServer(id, data)
export const deleteServer = (id) => adminService.deleteServer(id)
export const getAdminContainers = (params) => adminService.getAdminContainers(params)
export const forceStopContainer = (id) => adminService.forceStopContainer(id)
export const forceDeleteContainer = (id) => adminService.forceDeleteContainer(id)
export const updateServerStatus = (id, data) => adminService.updateServerStatus(id, data)
export const getImageTemplates = () => adminService.getImageTemplates()
export const createImageTemplate = (data) => adminService.createImageTemplate(data)
export const updateImageTemplate = (id, data) => adminService.updateImageTemplate(id, data)
export const deleteImageTemplate = (id) => adminService.deleteImageTemplate(id)
export const syncImages = () => adminService.syncImages()
export const getOperationLogs = (params) => adminService.getOperationLogs(params)
export const getSystemConfig = () => adminService.getSystemConfig()
export const updateSystemConfig = (data) => adminService.updateSystemConfig(data)

export default adminService
