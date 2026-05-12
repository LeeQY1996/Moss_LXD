import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import authApi from '@/api/auth'
import { getToken, setToken, removeToken, setRefreshToken, removeRefreshToken } from '@/utils/storage'

export const useUserStore = defineStore('user', () => {
  const token = ref(getToken() || '')
  const userInfo = ref({})

  const isAdmin = computed(() => userInfo.value?.role === 'admin')
  const mustChangePassword = computed(() => userInfo.value?.must_change_password || false)
  const mustSetEmail = computed(() => userInfo.value?.must_set_email || false)
  const accessibleServerIds = computed(() => userInfo.value?.accessible_server_ids || [])

  async function login(credentials) {
    const res = await authApi.login(credentials)
    setToken(res.data.access_token)
    setRefreshToken(res.data.refresh_token)
    token.value = res.data.access_token
    return res
  }

  async function register(data) {
    return await authApi.register(data)
  }

  function logout() {
    token.value = ''
    userInfo.value = {}
    removeToken()
    removeRefreshToken()
  }

  function setTokenValue(t) {
    token.value = t
    setToken(t)
  }

  function setRefreshTokenValue(t) {
    setRefreshToken(t)
  }

  async function fetchUser() {
    const res = await authApi.getMe()
    userInfo.value = res.data
    return res.data
  }

  async function changePassword(data) {
    return await authApi.changePassword(data)
  }

  async function setEmail(data) {
    return await authApi.setEmail(data)
  }

  return {
    token,
    userInfo,
    isAdmin,
    mustChangePassword,
    mustSetEmail,
    accessibleServerIds,
    login,
    register,
    logout,
    setToken: setTokenValue,
    setRefreshToken: setRefreshTokenValue,
    fetchUser,
    changePassword,
    setEmail
  }
})
