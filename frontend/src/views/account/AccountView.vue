<template>
  <div>
    <h2 style="margin-bottom: 16px">{{ $t('account.title') }}</h2>
    <el-row :gutter="16">
      <el-col :span="10">
        <el-card>
          <template #header>{{ $t('account.info') }}</template>
          <el-descriptions :column="1" border>
            <el-descriptions-item :label="$t('auth.username')">{{ userStore.userInfo?.username }}</el-descriptions-item>
            <el-descriptions-item :label="$t('auth.realName')">{{ userStore.userInfo?.real_name || '-' }}</el-descriptions-item>
            <el-descriptions-item :label="$t('auth.email')">{{ userStore.userInfo?.email || '-' }}</el-descriptions-item>
            <el-descriptions-item :label="$t('admin.role')">
              <el-tag :type="userStore.userInfo?.role === 'admin' ? 'danger' : 'info'">
                {{ userStore.userInfo?.role === 'admin' ? $t('admin.admin') : $t('admin.user') }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item :label="$t('common.status')">
              <el-tag :type="userStore.userInfo?.status === 'approved' ? 'success' : 'warning'">
                {{ userStore.userInfo?.status }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item :label="$t('admin.portSSH')">{{ userStore.userInfo?.port_ssh || '-' }}</el-descriptions-item>
            <el-descriptions-item :label="$t('admin.portJupyter')">{{ userStore.userInfo?.port_jupyter || '-' }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
      <el-col :span="14">
        <el-card style="margin-bottom: 16px">
          <template #header>{{ $t('account.changeEmail') }}</template>
          <el-form :model="emailForm" :rules="emailRules" ref="emailFormRef" label-position="top" style="max-width: 400px">
            <el-form-item :label="$t('auth.email')" prop="email">
              <el-input v-model="emailForm.email" :placeholder="userStore.userInfo?.email || $t('account.emailPlaceholder')" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handleEmail" :loading="emailLoading">{{ $t('account.saveEmail') }}</el-button>
            </el-form-item>
          </el-form>
        </el-card>
        <el-card>
          <template #header>{{ $t('account.changePassword') }}</template>
          <el-form :model="pwForm" :rules="pwRules" ref="pwFormRef" label-position="top" style="max-width: 400px">
            <el-form-item :label="$t('account.oldPassword')" prop="old_password">
              <el-input v-model="pwForm.old_password" type="password" show-password />
            </el-form-item>
            <el-form-item :label="$t('account.newPassword')" prop="new_password">
              <el-input v-model="pwForm.new_password" type="password" show-password />
            </el-form-item>
            <el-form-item :label="$t('account.confirmPassword')" prop="confirm_password">
              <el-input v-model="pwForm.confirm_password" type="password" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handlePassword" :loading="pwLoading">{{ $t('account.savePassword') }}</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import authApi from '@/api/auth'

const { t } = useI18n()
const userStore = useUserStore()

const emailForm = reactive({ email: '' })
const pwForm = reactive({ old_password: '', new_password: '', confirm_password: '' })
const emailLoading = ref(false)
const pwLoading = ref(false)
const emailFormRef = ref()
const pwFormRef = ref()

const emailRules = {
  email: [
    { required: true, message: () => t('account.emailRequired'), trigger: 'blur' },
    { type: 'email', message: () => t('account.emailInvalid'), trigger: 'blur' }
  ]
}
const pwRules = {
  old_password: [{ required: true, message: () => t('account.oldPasswordRequired'), trigger: 'blur' }],
  new_password: [
    { required: true, message: () => t('account.newPasswordRequired'), trigger: 'blur' },
    { min: 6, message: () => t('account.passwordMinLength'), trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: () => t('account.confirmPasswordRequired'), trigger: 'blur' },
    { validator: (rule, value, callback) => {
      value !== pwForm.new_password ? callback(new Error(t('account.passwordMismatch'))) : callback()
    }, trigger: 'blur' }
  ]
}

async function handleEmail() {
  try {
    await emailFormRef.value.validate()
  } catch { return }
  emailLoading.value = true
  try {
    await authApi.setEmail({ email: emailForm.email })
    await userStore.fetchUser()
    emailForm.email = ''
    ElMessage.success(t('account.emailChanged'))
  } catch {} finally {
    emailLoading.value = false
  }
}

async function handlePassword() {
  try {
    await pwFormRef.value.validate()
  } catch { return }
  pwLoading.value = true
  try {
    await authApi.changePassword({ old_password: pwForm.old_password, new_password: pwForm.new_password })
    pwForm.old_password = ''
    pwForm.new_password = ''
    pwForm.confirm_password = ''
    ElMessage.success(t('account.passwordChanged'))
  } catch {} finally {
    pwLoading.value = false
  }
}
</script>
