<template>
  <div class="auth-page">
    <h2>{{ $t('app.name') }}</h2>
    <el-form :model="form" :rules="rules" ref="formRef" label-position="top">
      <el-form-item :label="$t('auth.username')" prop="username">
        <el-input v-model="form.username" />
      </el-form-item>
      <el-form-item :label="$t('auth.password')" prop="password">
        <el-input v-model="form.password" type="password" show-password />
      </el-form-item>
      <el-form-item :label="$t('auth.confirmPassword')" prop="confirmPassword">
        <el-input v-model="form.confirmPassword" type="password" show-password />
      </el-form-item>
      <el-form-item :label="$t('auth.realName')" prop="real_name">
        <el-input v-model="form.real_name" />
      </el-form-item>
      <el-form-item :label="$t('auth.email')" prop="email">
        <el-input v-model="form.email" />
      </el-form-item>
      <el-form-item :label="$t('auth.purpose')" prop="purpose">
        <el-input v-model="form.purpose" type="textarea" :rows="3" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="handleRegister" :loading="loading" style="width: 100%">
          {{ $t('auth.registerBtn') }}
        </el-button>
      </el-form-item>
    </el-form>
    <div class="auth-footer">
      <span>{{ $t('auth.hasAccount') }}</span>
      <el-link type="primary" @click="$router.push('/login')">{{ $t('auth.goLogin') }}</el-link>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import authApi from '@/api/auth'

const router = useRouter()
const { t } = useI18n()
const form = reactive({ username: '', password: '', confirmPassword: '', real_name: '', email: '', purpose: '' })
const loading = ref(false)
const formRef = ref()

const rules = {
  username: [{ required: true, message: () => t('auth.usernameRequired'), trigger: 'blur' }],
  password: [{ required: true, message: () => t('auth.passwordRequired'), trigger: 'blur' }],
  confirmPassword: [
    { required: true, message: () => t('auth.confirmPasswordRequired'), trigger: 'blur' },
    { validator: (rule, value, callback) => {
      value !== form.password ? callback(new Error(t('auth.passwordMismatch'))) : callback()
    }, trigger: 'blur' }
  ],
  real_name: [{ required: true, message: () => t('auth.realNameRequired'), trigger: 'blur' }],
  email: [
    { required: true, message: () => t('auth.emailRequired'), trigger: 'blur' },
    { type: 'email', message: () => t('auth.emailInvalid'), trigger: 'blur' }
  ]
}

async function handleRegister() {
  try {
    await formRef.value.validate()
  } catch { return }
  loading.value = true
  try {
    const data = { ...form }
    delete data.confirmPassword
    await authApi.register(data)
    ElMessage.success(t('auth.registerSuccess'))
    router.push('/login')
  } catch {} finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.auth-page {
  text-align: center;
  max-width: 400px;
  margin: 0 auto;
  padding: 60px 20px;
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
</style>
