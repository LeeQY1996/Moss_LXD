<template>
  <el-switch
    v-model="isEn"
    :active-text="'EN'"
    :inactive-text="'中'"
    @change="toggleLang"
    style="--el-switch-on-color: #409eff"
  />
</template>

<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useSettingsStore } from '@/stores/settings'

const { locale } = useI18n()
const settingsStore = useSettingsStore()
const isEn = ref(settingsStore.locale === 'en-US')

function toggleLang(val) {
  const lang = val ? 'en-US' : 'zh-CN'
  locale.value = lang
  settingsStore.setLocale(lang)
  document.documentElement.lang = lang
}
</script>
