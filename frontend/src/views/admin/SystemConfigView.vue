<template>
  <div class="system-config">
    <div class="page-header">
      <h2>{{ $t('admin.systemConfig') }}</h2>
    </div>

    <el-card v-loading="loading" class="config-card">
      <el-form :model="config" label-width="140px">
        <h3 class="section-title">{{ $t('admin.registrationSettings') }}</h3>
        <el-form-item :label="$t('admin.enableRegistration')">
          <el-switch v-model="config.enable_registration" />
        </el-form-item>
        <el-form-item :label="$t('admin.requireApproval')">
          <el-switch v-model="config.require_approval" />
        </el-form-item>

        <el-divider />

        <h3 class="section-title">{{ $t('admin.resourceLimits') }}</h3>
        <el-form-item :label="$t('admin.fileTransferCPU')">
          <el-input-number v-model="config.file_transfer_cpu" :min="1" :max="64" />
        </el-form-item>
        <el-form-item :label="$t('admin.fileTransferMemory')">
          <el-input-number v-model="config.file_transfer_memory_gb" :min="1" :max="128" />
          <span style="margin-left: 8px; color: var(--q-text-muted)">GB</span>
        </el-form-item>

        <el-divider />

        <h3 class="section-title">{{ $t('admin.serverSettings') }}</h3>
        <el-form-item :label="$t('admin.heartbeatInterval')">
          <el-input-number v-model="config.heartbeat_interval" :min="10" :max="300" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="saveConfig" :loading="saving">
            {{ $t('common.save') }}
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { getSystemConfig, updateSystemConfig } from '@/api/admin'

const { t } = useI18n()

const loading = ref(false)
const saving = ref(false)
const config = ref({
  enable_registration: true,
  require_approval: true,
  file_transfer_cpu: 1,
  file_transfer_memory_gb: 2,
  heartbeat_interval: 30
})

async function fetchConfig() {
  loading.value = true
  try {
    const res = await getSystemConfig()
    const items = res.data.items || res.data
    if (Array.isArray(items)) {
      const map = {}
      for (const item of items) {
        map[item.key] = item.value
      }
      config.value = {
        enable_registration: map.enable_registration !== 'false',
        require_approval: map.require_approval !== 'false',
        file_transfer_cpu: parseInt(map.file_transfer_cpu) || 1,
        file_transfer_memory_gb: parseInt(map.file_transfer_memory_gb) || 2,
        heartbeat_interval: parseInt(map.heartbeat_interval) || 30
      }
    }
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    loading.value = false
  }
}

async function saveConfig() {
  saving.value = true
  try {
    const configs = {
      enable_registration: String(config.value.enable_registration),
      require_approval: String(config.value.require_approval),
      file_transfer_cpu: String(config.value.file_transfer_cpu),
      file_transfer_memory_gb: String(config.value.file_transfer_memory_gb),
      heartbeat_interval: String(config.value.heartbeat_interval)
    }
    await updateSystemConfig({ configs })
    ElMessage.success(t('common.success'))
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  fetchConfig()
})
</script>

<style lang="scss" scoped>
.system-config {
  padding: 20px;
}
.page-header {
  margin-bottom: 20px;
  h2 {
    color: var(--q-text-primary);
    margin: 0;
  }
}
.config-card {
  background: var(--q-bg-card);
  border: 1px solid var(--q-border);
  max-width: 700px;
}
.section-title {
  color: var(--q-accent);
  margin: 0 0 16px 0;
  font-size: 16px;
}
</style>
