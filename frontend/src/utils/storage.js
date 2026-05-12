const TOKEN_KEY = 'moss_token'
const REFRESH_TOKEN_KEY = 'moss_refresh_token'
const LOCALE_KEY = 'moss_locale'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function removeToken() {
  localStorage.removeItem(TOKEN_KEY)
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY)
}

export function setRefreshToken(token) {
  localStorage.setItem(REFRESH_TOKEN_KEY, token)
}

export function removeRefreshToken() {
  localStorage.removeItem(REFRESH_TOKEN_KEY)
}

export function getLocale() {
  return localStorage.getItem(LOCALE_KEY) || 'zh-CN'
}

export function setLocale(locale) {
  localStorage.setItem(LOCALE_KEY, locale)
}
