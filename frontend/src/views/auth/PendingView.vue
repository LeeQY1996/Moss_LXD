<template>
  <div class="status-page">
    <el-result icon="info" :title="$t('auth.pendingTitle')" :sub-title="$t('auth.pendingDesc')">
      <template #extra>
        <el-button @click="handleLogout">{{ $t('nav.logout') }}</el-button>
      </template>
    </el-result>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

function handleLogout() {
  userStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.status-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--q-bg-primary);
}
</style>
