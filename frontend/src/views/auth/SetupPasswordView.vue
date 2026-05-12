<template>
  <div class="auth-page">
    <h2 style="text-align: center; margin-bottom: 24px">{{ $t('auth.setupPasswordTitle') }}</h2>
    <p class="setup-desc">{{ $t('auth.setupPasswordDesc') }}</p>
    <el-form :model="form" :rules="rules" ref="formRef" label-position="top">
      <el-form-item :label="$t('account.oldPassword')" prop="old_password">
        <el-input v-model="form.old_password" type="password" show-password />
      </el-form-item>
      <el-form-item :label="$t('account.newPassword')" prop="new_password">
        <el-input v-model="form.new_password" type="password" show-password />
      </el-form-item>
      <el-form-item :label="$t('account.confirmPassword')" prop="confirm_password">
        <el-input v-model="form.confirm_password" type="password" show-password />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="handleSubmit" :loading="loading" style="width: 100%">
          {{ $t('auth.confirmChange') }}
        </el-button>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import authApi from '@/api/auth'

const router = useRouter()
const { t } = useI18n()
const userStore = useUserStore()
const form = reactive({ old_password: '', new_password: '', confirm_password: '' })
const loading = ref(false)
const formRef = ref()

const rules = {
  old_password: [{ required: true, message: () => t('auth.oldPasswordRequired'), trigger: 'blur' }],
  new_password: [
    { required: true, message: () => t('auth.newPasswordRequired'), trigger: 'blur' },
    { min: 6, message: () => t('auth.passwordMinLength'), trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: () => t('auth.confirmPasswordRequired'), trigger: 'blur' },
    { validator: (rule, value, callback) => {
      value !== form.new_password ? callback(new Error(t('auth.passwordMismatch'))) : callback()
    }, trigger: 'blur' }
  ]
}

async function handleSubmit() {
  try {
    await formRef.value.validate()
  } catch { return }
  loading.value = true
  try {
    await authApi.changePassword({ old_password: form.old_password, new_password: form.new_password })
    userStore.userInfo.must_change_password = false
    ElMessage.success(t('auth.passwordChanged'))
    if (userStore.mustSetEmail) {
      router.push('/setup/email')
    } else {
      router.push('/')
    }
  } catch {} finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.auth-page {
  max-width: 400px;
  margin: 0 auto;
  padding: 80px 20px;
}
.setup-desc {
  text-align: center;
  color: var(--q-text-secondary);
  margin-bottom: 24px;
}
</style>
