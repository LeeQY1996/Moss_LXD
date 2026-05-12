<template>
  <div class="auth-page">
    <h2 style="text-align: center; margin-bottom: 24px">{{ $t('auth.setupEmailTitle') }}</h2>
    <p class="setup-desc">{{ $t('auth.setupEmailDesc') }}</p>
    <el-form :model="form" :rules="rules" ref="formRef" label-position="top">
      <el-form-item :label="$t('auth.email')" prop="email">
        <el-input v-model="form.email" :placeholder="$t('account.emailPlaceholder')" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" @click="handleSubmit" :loading="loading" style="width: 100%">
          {{ $t('auth.setupConfirm') }}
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
const form = reactive({ email: '' })
const loading = ref(false)
const formRef = ref()

const rules = {
  email: [
    { required: true, message: () => t('auth.emailRequired'), trigger: 'blur' },
    { type: 'email', message: () => t('auth.emailInvalid'), trigger: 'blur' }
  ]
}

async function handleSubmit() {
  try {
    await formRef.value.validate()
  } catch { return }
  loading.value = true
  try {
    await authApi.setEmail({ email: form.email })
    userStore.userInfo.must_set_email = false
    ElMessage.success(t('auth.emailSetSuccess'))
    router.push('/')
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
