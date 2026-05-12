import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getLocale, setLocale as saveLocale } from '@/utils/storage'

export const useSettingsStore = defineStore('settings', () => {
  const locale = ref(getLocale())
  const sidebarCollapsed = ref(false)

  function setLocale(lang) {
    locale.value = lang
    saveLocale(lang)
  }

  function toggleSidebar() {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }

  return {
    locale,
    sidebarCollapsed,
    setLocale,
    toggleSidebar
  }
})
