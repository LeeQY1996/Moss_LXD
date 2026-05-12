import api from './index'

export default {
  login(credentials) {
    return api.post('/auth/login', credentials)
  },
  register(data) {
    return api.post('/auth/register', data)
  },
  refreshToken(refreshToken) {
    return api.post('/auth/refresh', { refresh_token: refreshToken })
  },
  getMe() {
    return api.get('/auth/me')
  },
  changePassword(data) {
    return api.post('/auth/change-password', data)
  },
  setEmail(data) {
    return api.post('/auth/set-email', data)
  }
}
