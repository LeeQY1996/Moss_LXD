<template>
  <div class="auth-page">
    <h2>{{ $t('app.name') }}</h2>
    <el-form :model="form" :rules="rules" ref="formRef" label-position="top">
      <el-form-item :label="$t('auth.username')" prop="username">
        <el-input v-model="form.username" />
      </el-form-item>
      <el-form-item :label="$t('auth.password')" prop="password">
        <el-input v-model="form.password" type="password" show-password @keyup.enter="handleLogin" />
      </el-form-item>
      <el-form-item v-if="errorMsg" class="login-error-form">
        <el-alert :title="errorMsg" type="error" :closable="false" show-icon />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="handleLogin" :loading="loading" style="width: 100%">
          {{ $t('auth.loginBtn') }}
        </el-button>
      </el-form-item>
    </el-form>
    <div class="auth-footer">
      <span>{{ $t('auth.noAccount') }}</span>
      <el-link type="primary" @click="$router.push('/register')">{{ $t('auth.goRegister') }}</el-link>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useUserStore } from '@/stores/user'
import { useWebsocketStore } from '@/stores/websocket'
import { ElMessage } from 'element-plus'
import authApi from '@/api/auth'

const router = useRouter()
const { t, locale } = useI18n()
const userStore = useUserStore()
const wsStore = useWebsocketStore()

const form = reactive({ username: '', password: '' })
const loading = ref(false)
const errorMsg = ref('')
const formRef = ref()

const rules = {
  username: [{ required: true, message: () => t('auth.usernameRequired'), trigger: 'blur' }],
  password: [{ required: true, message: () => t('auth.passwordRequired'), trigger: 'blur' }]
}

async function handleLogin() {
  try {
    await formRef.value.validate()
  } catch { return }
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await authApi.login(form)
    userStore.setToken(res.data.access_token)
    userStore.setRefreshToken(res.data.refresh_token)
    await userStore.fetchUser()
    ElMessage.success(t('auth.loginSuccess'))
    wsStore.connect(userStore.token)
    if (res.data.must_change_password) {
      router.push('/setup/password')
    } else if (res.data.must_set_email) {
      router.push('/setup/email')
    } else {
      router.push('/')
    }
  } catch (e) {
    if (e.response?.status === 401) {
      const detail = e.response.data?.detail
      if (typeof detail === 'object' && detail.message) {
        errorMsg.value = detail.message
      } else if (typeof detail === 'string') {
        errorMsg.value = detail
      } else {
        errorMsg.value = t('auth.loginFailed')
      }
    } else if (e.response?.status === 400) {
      errorMsg.value = e.response.data?.detail || t('auth.loginFailed')
    }
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.auth-page {
  text-align: center;
  max-width: 400px;
  margin: 0 auto;
  padding: 80px 20px;
  h2 {
    font-family: 'Orbitron', sans-serif;
    color: var(--q-accent);
    margin-bottom: 32px;
    font-size: 24px;
  }
}
.auth-footer {
  margin-top: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.login-error-form {
  margin-bottom: 0;
}
</style>
