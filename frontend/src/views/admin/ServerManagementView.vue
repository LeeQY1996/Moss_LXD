<template>
  <div class="server-management">
    <div class="page-header">
      <h2>{{ $t('admin.serverMgmt') }}</h2>
      <el-button type="primary" @click="openAdd">{{ $t('admin.addServer') }}</el-button>
    </div>

    <el-table :data="servers" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="name" :label="$t('admin.serverName')" />
      <el-table-column prop="host" :label="$t('admin.serverIP')" />
      <el-table-column prop="status" :label="$t('common.status')" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 'online' ? 'success' : 'danger'" size="small">
            {{ row.status }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="last_heartbeat" :label="$t('server.lastHeartbeat')">
        <template #default="{ row }">
          {{ formatTime(row.last_heartbeat) }}
        </template>
      </el-table-column>
      <el-table-column :label="$t('common.action')" width="180" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click="openEdit(row)">
            {{ $t('common.edit') }}
          </el-button>
          <el-button size="small" type="danger" @click="confirmDelete(row)">
            {{ $t('common.delete') }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- Add/Edit Dialog -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? $t('admin.editServer') : $t('admin.addServer')" width="600px">
      <el-form :model="form" label-width="140px">
        <el-form-item :label="$t('admin.serverName')">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item :label="$t('server.hostname')">
          <el-input v-model="form.hostname" placeholder="server1" />
        </el-form-item>
        <el-form-item :label="$t('admin.serverIP')">
          <el-input v-model="form.host" placeholder="192.168.1.100" />
        </el-form-item>
        <el-form-item :label="$t('server.agentPort')">
          <el-input-number v-model="form.agent_port" :min="1" :max="65535" />
        </el-form-item>
        <el-form-item :label="$t('admin.agentToken')">
          <el-input v-model="form.agent_token" type="password" show-password />
        </el-form-item>
        <el-form-item :label="$t('server.cpuTotal')">
          <el-input-number v-model="form.cpu_total" :min="1" :max="256" :step="0.5" />
        </el-form-item>
        <el-form-item :label="$t('server.memoryTotal')">
          <el-input-number v-model="form.memory_gb" :min="1" :max="2048" />
          <span style="margin-left: 8px; color: var(--q-text-muted)">GB</span>
        </el-form-item>
        <el-form-item :label="$t('server.cpuReserve')">
          <el-input-number v-model="form.cpu_reserve" :min="0" :max="256" :step="0.5" />
        </el-form-item>
        <el-form-item :label="$t('server.memoryReserve')">
          <el-input-number v-model="form.memory_reserve_gb" :min="0" :max="2048" />
          <span style="margin-left: 8px; color: var(--q-text-muted)">GB</span>
        </el-form-item>
        <el-form-item :label="$t('admin.imageRemote')">
          <el-input v-model="form.image_remote" :placeholder="$t('admin.imageRemoteHint')" />
        </el-form-item>
        <el-form-item :label="$t('server.portRange')">
          <div style="display: flex; gap: 8px; align-items: center">
            <el-input-number v-model="form.port_range_start" :min="1" :max="65535" controls-position="right" style="width: 140px" />
            <span>-</span>
            <el-input-number v-model="form.port_range_end" :min="1" :max="65535" controls-position="right" style="width: 140px" />
          </div>
        </el-form-item>
        <el-form-item :label="$t('server.managementServer')">
          <el-switch v-model="form.is_management_server" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="saveServer" :loading="saving">
          {{ $t('common.confirm') }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Delete Dialog -->
    <el-dialog v-model="deleteVisible" :title="$t('common.confirmDelete')" width="400px">
      <p>{{ $t('admin.deleteServerConfirm') }}</p>
      <template #footer>
        <el-button @click="deleteVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="danger" @click="doDelete" :loading="deleting">
          {{ $t('common.confirm') }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { getServers, createServer, updateServer, deleteServer } from '@/api/admin'
import { formatTime } from '@/utils/format'
import { sortServers } from '@/utils/sort'

const { t } = useI18n()

const loading = ref(false)
const servers = ref([])

const dialogVisible = ref(false)
const isEdit = ref(false)
const form = ref({})
const saving = ref(false)
const deleteVisible = ref(false)
const deleteTarget = ref(null)
const deleting = ref(false)

async function fetchServers() {
  loading.value = true
  try {
    const res = await getServers()
    servers.value = sortServers(res.data.items || res.data)
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    loading.value = false
  }
}

function openAdd() {
  isEdit.value = false
  form.value = {
    name: '', hostname: '', host: '', agent_port: 9100, agent_token: '',
    cpu_total: 32, memory_gb: 64, cpu_reserve: 16, memory_reserve_gb: 16,
    image_remote: '', port_range_start: null, port_range_end: null, is_management_server: false
  }
  dialogVisible.value = true
}

function openEdit(row) {
  isEdit.value = true
  form.value = {
    ...row,
    memory_gb: row.memory_total ? Math.round(row.memory_total / (1024 * 1024 * 1024)) : 64,
    memory_reserve_gb: row.memory_reserve ? Math.round(row.memory_reserve / (1024 * 1024 * 1024)) : 16
  }
  dialogVisible.value = true
}

function buildPayload() {
  const p = { ...form.value }
  p.memory_total = (p.memory_gb || 0) * 1024 * 1024 * 1024
  p.memory_reserve = (p.memory_reserve_gb || 0) * 1024 * 1024 * 1024
  delete p.memory_gb
  delete p.memory_reserve_gb
  delete p.id
  delete p.status
  delete p.last_heartbeat
  delete p.created_at
  delete p.cpu_allocated
  delete p.memory_allocated
  delete p.cpu_allocatable
  delete p.memory_allocatable
  delete p.container_count
  return p
}

async function saveServer() {
  saving.value = true
  try {
    if (isEdit.value) {
      await updateServer(form.value.id, buildPayload())
    } else {
      await createServer(buildPayload())
    }
    ElMessage.success(t('common.success'))
    dialogVisible.value = false
    fetchServers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    saving.value = false
  }
}

function confirmDelete(row) {
  deleteTarget.value = row
  deleteVisible.value = true
}

async function doDelete() {
  deleting.value = true
  try {
    await deleteServer(deleteTarget.value.id)
    ElMessage.success(t('common.success'))
    deleteVisible.value = false
    fetchServers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    deleting.value = false
  }
}

onMounted(() => {
  fetchServers()
})
</script>

<style lang="scss" scoped>
.server-management {
  padding: 20px;
}
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  h2 {
    color: var(--q-text-primary);
    margin: 0;
  }
}
</style>
