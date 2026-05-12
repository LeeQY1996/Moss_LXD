<template>
  <div class="status-page">
    <el-result icon="error" :title="$t('auth.rejectedTitle')" :sub-title="$t('auth.rejectedDesc')">
      <template #extra>
        <p v-if="userStore.userInfo?.reject_reason" class="reject-reason">
          <strong>{{ $t('auth.rejectReason') }}:</strong> {{ userStore.userInfo.reject_reason }}
        </p>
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
.reject-reason {
  margin-bottom: 16px;
}
</style>
