<template>
  <div class="dashboard">
    <h2>{{ $t('nav.dashboard') }}</h2>
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6">
        <el-card>
          <div class="stat-item">
            <div class="stat-icon" style="background: linear-gradient(135deg, #409eff, #67c23a)">
              <el-icon><VideoPlay /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.running }}</div>
              <div class="stat-label">{{ $t('dashboard.running') }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-item">
            <div class="stat-icon" style="background: linear-gradient(135deg, #8aa2c9, #5a7399)">
              <el-icon><VideoPause /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.stopped }}</div>
              <div class="stat-label">{{ $t('dashboard.stopped') }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-item">
            <div class="stat-icon" style="background: linear-gradient(135deg, #00a8ff, #b967ff)">
              <el-icon><Loading /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.creating }}</div>
              <div class="stat-label">{{ $t('dashboard.creating') }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-item">
            <div class="stat-icon" style="background: linear-gradient(135deg, #ff3366, #ffaa00)">
              <el-icon><Warning /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.error }}</div>
              <div class="stat-label">{{ $t('dashboard.error') }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <h3 style="margin-top: 24px">{{ $t('dashboard.serverResources') }}</h3>
    <el-row :gutter="16">
      <el-col :span="8" v-for="server in serverStore.servers" :key="server.id">
        <el-card>
          <div class="server-res-header">
            <span>{{ server.name }}</span>
            <div>
              <el-tag :type="server.status === 'online' ? 'success' : 'info'" style="margin-right: 8px">
                {{ server.status }}
              </el-tag>
              <el-button size="small" text @click="$router.push(`/servers/${server.id}`)">
                {{ $t('server.viewDetail') }}
              </el-button>
            </div>
          </div>
          <div class="res-progress">
            <div class="res-label">{{ $t('common.cpu') }} {{ getCpuAllocated(server) }} / {{ getCpuTotal(server) }} {{ $t('common.core') }}</div>
            <el-progress :percentage="getCpuPercent(server)" :color="progressColors" />
          </div>
          <div class="res-progress">
            <div class="res-label">{{ $t('common.memory') }} {{ getMemAllocated(server) }} / {{ getMemTotal(server) }} GB</div>
            <el-progress :percentage="getMemPercent(server)" :color="progressColors" />
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- Containers Section -->
    <div class="section-header">
      <h3>{{ $t('nav.containers') }}</h3>
      <router-link to="/containers/create">
        <el-button type="primary" size="small">{{ $t('container.createContainer') }}</el-button>
      </router-link>
    </div>
    <div v-loading="containerStore.loading">
      <el-row :gutter="20" v-if="sortedContainers.length">
        <el-col :xs="24" :sm="12" :lg="8" v-for="c in sortedContainers" :key="c.id">
          <ContainerCard
            :container="c"
            @start="handleStart"
            @stop="handleStop"
            @restart="handleRestart"
            @delete="confirmDelete"
            @detail="showDetail"
            @switchMode="handleSwitchMode"
            @adjustResources="handleAdjustResources"
          />
        </el-col>
      </el-row>
      <el-empty v-else :description="$t('container.noContainers')" />
    </div>

    <h3 style="margin-top: 24px">{{ $t('dashboard.recentLogs') }}</h3>
    <el-card>
      <el-table :data="logs" size="small">
        <el-table-column prop="action" :label="$t('dashboard.action')" min-width="160" />
        <el-table-column prop="target_type" :label="$t('dashboard.target')" min-width="120" />
        <el-table-column prop="created_at" :label="$t('dashboard.time')" min-width="180">
          <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- Container Start Dialog -->
    <el-dialog v-model="startVisible" :title="startForm.mode === 'file_transfer' ? $t('container.startTransferTitle') : $t('container.startComputeTitle')" width="460px">
      <el-alert v-if="startForm.mode === 'file_transfer'" type="info" :closable="false" style="margin-bottom: 16px">
        {{ $t('container.startTransferDesc') }}
      </el-alert>
      <el-alert v-else type="info" :closable="false" style="margin-bottom: 16px">
        {{ $t('container.startComputeDesc') }}
      </el-alert>
      <el-form v-if="startForm.mode !== 'file_transfer'" label-width="100px">
        <el-form-item :label="$t('common.cpu')">
          <el-input-number v-model="startForm.cpu_limit" :min="1" />
          <span style="margin-left: 8px; color: var(--q-text-muted)">{{ $t('common.core') }}</span>
        </el-form-item>
        <el-form-item :label="$t('common.memory')">
          <el-input-number v-model="startForm.memory_gb" :min="1" />
          <span style="margin-left: 8px; color: var(--q-text-muted)">GB</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="startVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="doStart" :loading="starting">
          {{ startForm.mode === 'file_transfer' ? $t('container.startTransfer') : $t('container.startCompute') }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Container Delete Dialog -->
    <el-dialog v-model="deleteVisible" :title="$t('container.deleteTitle')" width="460px">
      <p style="color: #f56c6c; margin-bottom: 12px">{{ $t('container.deleteWarning1') }}</p>
      <p style="margin-bottom: 12px">{{ $t('container.deleteWarning2') }}</p>
      <p style="margin-bottom: 8px">{{ $t('container.deleteTypeHint') }}</p>
      <el-input v-model="deleteConfirmText" :placeholder="$t('container.deletePlaceholder')" />
      <template #footer>
        <el-button @click="deleteVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="danger" @click="doDelete" :loading="deleting" :disabled="deleteConfirmText !== 'DELETE'">
          {{ $t('common.confirm') }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Switch Mode Dialog -->
    <el-dialog v-model="switchModeVisible" :title="$t('container.switchToCompute')" width="460px">
      <el-alert type="info" :closable="false" style="margin-bottom: 16px">
        {{ $t('container.switchToComputeDesc') }}
      </el-alert>
      <el-form label-width="100px">
        <el-form-item :label="$t('common.cpu')">
          <el-input-number v-model="switchModeForm.cpu_limit" :min="1" />
          <span style="margin-left: 8px; color: var(--q-text-muted)">{{ $t('common.core') }}</span>
        </el-form-item>
        <el-form-item :label="$t('common.memory')">
          <el-input-number v-model="switchModeForm.memory_gb" :min="1" />
          <span style="margin-left: 8px; color: var(--q-text-muted)">GB</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="switchModeVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="doSwitchMode" :loading="switching">
          {{ $t('container.switchToCompute') }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Adjust Resources Dialog -->
    <el-dialog v-model="adjustVisible" :title="$t('container.adjustResources')" width="460px">
      <el-form label-width="100px">
        <el-form-item :label="$t('common.cpu')">
          <el-input-number v-model="adjustForm.cpu_limit" :min="1" />
          <span style="margin-left: 8px; color: var(--q-text-muted)">{{ $t('common.core') }}</span>
        </el-form-item>
        <el-form-item :label="$t('common.memory')">
          <el-input-number v-model="adjustForm.memory_gb" :min="1" />
          <span style="margin-left: 8px; color: var(--q-text-muted)">GB</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="adjustVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="doAdjust" :loading="adjusting">
          {{ $t('common.confirm') }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Container Detail Drawer -->
    <el-drawer v-model="detailVisible" :title="detailContainer?.display_name || detailContainer?.container_name" size="500px">
      <template v-if="detailContainer">
        <el-descriptions :column="1" border>
          <el-descriptions-item :label="$t('common.status')">
            <el-tag :type="detailContainer.status === 'running' ? 'success' : 'danger'" size="small">
              {{ detailContainer.status }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item :label="$t('container.containerName')">{{ detailContainer.container_name }}</el-descriptions-item>
          <el-descriptions-item :label="$t('container.image')">{{ detailContainer.image }}</el-descriptions-item>
          <el-descriptions-item :label="$t('container.server')">{{ detailContainer.server_name }}</el-descriptions-item>
          <el-descriptions-item :label="$t('common.cpu')">{{ detailContainer.cpu_limit }} {{ $t('common.core') }}</el-descriptions-item>
          <el-descriptions-item :label="$t('common.memory')">{{ formatMemory(detailContainer.memory_limit) }}</el-descriptions-item>
          <el-descriptions-item :label="$t('container.mode')">{{ detailContainer.mode }}</el-descriptions-item>
        </el-descriptions>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { useContainerStore } from '@/stores/container'
import { useServerStore } from '@/stores/server'
import { useWebsocketStore } from '@/stores/websocket'
import { useUserStore } from '@/stores/user'
import { usePolling } from '@/composables/usePolling'
import { formatDateTime } from '@/utils/format'
import adminApi from '@/api/admin'
import { startContainer, stopContainer, restartContainer, deleteContainer, switchContainerMode, adjustContainerResources, getMyLogs } from '@/api/container'
import ContainerCard from '@/components/container/ContainerCard.vue'
import { serverNum } from '@/utils/sort'

const { t } = useI18n()
const containerStore = useContainerStore()
const serverStore = useServerStore()

const sortedContainers = computed(() =>
  [...containerStore.containers].sort((a, b) => serverNum(a.server_name) - serverNum(b.server_name))
)
const wsStore = useWebsocketStore()
const userStore = useUserStore()
const logs = ref([])

const stats = computed(() => {
  const c = containerStore.containers
  return {
    running: c.filter((i) => i.status === 'running').length,
    stopped: c.filter((i) => i.status === 'stopped').length,
    creating: c.filter((i) => i.status === 'creating').length,
    error: c.filter((i) => i.status === 'error').length
  }
})

function getCpuTotal(server) { return (server.cpu_total - server.cpu_reserve).toFixed(1) }
function getCpuAllocated(server) {
  const res = serverStore.getServerResources(server.id)
  return ((res?.allocated?.cpu) || 0).toFixed(1)
}
function getCpuPercent(server) {
  const total = server.cpu_total - server.cpu_reserve
  const res = serverStore.getServerResources(server.id)
  const allocated = (res?.allocated?.cpu) || 0
  return total > 0 ? Math.min(100, Math.round(allocated / total * 100)) : 0
}
function bytesToGB(bytes) { return bytes ? (bytes / (1024 ** 3)).toFixed(1) : '0' }
function getMemTotal(server) { return bytesToGB(server.memory_total - server.memory_reserve) }
function getMemAllocated(server) {
  const res = serverStore.getServerResources(server.id)
  return bytesToGB((res?.allocated?.memory) || 0)
}
function getMemPercent(server) {
  const total = server.memory_total - server.memory_reserve
  const res = serverStore.getServerResources(server.id)
  const allocated = (res?.allocated?.memory) || 0
  return total > 0 ? Math.min(100, Math.round(allocated / total * 100)) : 0
}

const progressColors = [
  { color: '#409eff', percentage: 60 },
  { color: '#e6a23c', percentage: 85 },
  { color: '#f56c6c', percentage: 100 }
]

// Container CRUD
const startVisible = ref(false)
const startTarget = ref(null)
const starting = ref(false)
const startForm = ref({ cpu_limit: 2, memory_gb: 4, mode: 'compute' })
const deleteVisible = ref(false)
const deleteTarget = ref(null)
const deleting = ref(false)
const deleteConfirmText = ref('')
const detailVisible = ref(false)
const detailContainer = ref(null)
const switchModeVisible = ref(false)
const switchModeTarget = ref(null)
const switching = ref(false)
const switchModeForm = ref({ cpu_limit: 2, memory_gb: 4 })
const adjustVisible = ref(false)
const adjustTarget = ref(null)
const adjusting = ref(false)
const adjustForm = ref({ cpu_limit: 2, memory_gb: 4 })

function formatMemory(bytes) {
  if (!bytes) return '-'
  const gb = bytes / (1024 * 1024 * 1024)
  return gb >= 1 ? `${Math.round(gb)} GB` : `${Math.round(bytes / (1024 * 1024))} MB`
}

function handleStart(container, mode = 'compute') {
  startTarget.value = container
  startForm.value = {
    cpu_limit: container.cpu_limit || 2,
    memory_gb: container.memory_limit ? Math.round(container.memory_limit / (1024 * 1024 * 1024)) : 4,
    mode
  }
  startVisible.value = true
}

async function doStart() {
  starting.value = true
  try {
    const payload = {
      cpu_limit: startForm.value.mode === 'file_transfer' ? 1 : startForm.value.cpu_limit,
      memory_limit: (startForm.value.mode === 'file_transfer' ? 2 : startForm.value.memory_gb) * 1024 * 1024 * 1024,
      mode: startForm.value.mode
    }
    await startContainer(startTarget.value.id, payload)
    ElMessage.success(startForm.value.mode === 'file_transfer' ? t('container.transferModeRequested') : t('container.computeModeRequested'))
    startVisible.value = false
    containerStore.fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    starting.value = false
  }
}

async function handleStop(container) {
  try {
    await stopContainer(container.id)
    ElMessage.success(t('common.success'))
    containerStore.fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  }
}

async function handleRestart(container) {
  try {
    await restartContainer(container.id, {
      cpu_limit: container.cpu_limit || 2,
      memory_limit: container.memory_limit || (4 * 1024 * 1024 * 1024)
    })
    ElMessage.success(t('common.success'))
    containerStore.fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  }
}

async function handleSwitchMode(container, mode) {
  if (mode === 'file_transfer') {
    try {
      await switchContainerMode(container.id, { mode })
      ElMessage.success(t('common.success'))
      containerStore.fetchContainers()
    } catch (e) {
      ElMessage.error(t('common.error'))
    }
  } else {
    switchModeTarget.value = container
    switchModeForm.value = {
      cpu_limit: container.cpu_limit || 2,
      memory_gb: container.memory_limit ? Math.round(container.memory_limit / (1024 * 1024 * 1024)) : 4
    }
    switchModeVisible.value = true
  }
}

async function doSwitchMode() {
  switching.value = true
  try {
    await switchContainerMode(switchModeTarget.value.id, {
      mode: 'compute',
      cpu_limit: switchModeForm.value.cpu_limit,
      memory_limit: switchModeForm.value.memory_gb * 1024 * 1024 * 1024
    })
    ElMessage.success(t('common.success'))
    switchModeVisible.value = false
    containerStore.fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    switching.value = false
  }
}

function handleAdjustResources(container) {
  adjustTarget.value = container
  adjustForm.value = {
    cpu_limit: container.cpu_limit || 2,
    memory_gb: container.memory_limit ? Math.round(container.memory_limit / (1024 * 1024 * 1024)) : 4
  }
  adjustVisible.value = true
}

async function doAdjust() {
  adjusting.value = true
  try {
    await adjustContainerResources(adjustTarget.value.id, {
      cpu_limit: adjustForm.value.cpu_limit,
      memory_limit: adjustForm.value.memory_gb * 1024 * 1024 * 1024
    })
    ElMessage.success(t('common.success'))
    adjustVisible.value = false
    containerStore.fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    adjusting.value = false
  }
}

function confirmDelete(container) {
  deleteTarget.value = container
  deleteConfirmText.value = ''
  deleteVisible.value = true
}

async function doDelete() {
  if (deleteConfirmText.value !== 'DELETE') return
  deleting.value = true
  try {
    await deleteContainer(deleteTarget.value.id)
    ElMessage.success(t('container.deleteRequested'))
    deleteVisible.value = false
    containerStore.fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    deleting.value = false
  }
}

function showDetail(container) {
  detailContainer.value = container
  detailVisible.value = true
}

async function fetchData() {
  await containerStore.fetchContainers()
  await serverStore.fetchServers()
  for (const s of serverStore.servers) {
    await serverStore.fetchServerResources(s.id).catch(() => {})
  }
  if (userStore.isAdmin) {
    try {
      const res = await adminApi.getOperationLogs({ limit: 10 })
      logs.value = res.data
    } catch {}
  } else {
    try {
      const res = await getMyLogs({ limit: 10 })
      logs.value = res.data
    } catch {}
  }
}

usePolling(fetchData, 5000)

const onStatusChanged = (data) => {
  containerStore.updateContainerStatus(data.id, data.status)
}
const onHeartbeat = (data) => {
  serverStore.updateServerRealtime(data.server_id, data)
}

onMounted(() => {
  fetchData()
  wsStore.subscribe('container:status_changed', onStatusChanged)
  wsStore.subscribe('server:heartbeat', onHeartbeat)
})

onUnmounted(() => {
  wsStore.unsubscribe('container:status_changed', onStatusChanged)
  wsStore.unsubscribe('server:heartbeat', onHeartbeat)
})
</script>

<style lang="scss" scoped>
.dashboard {
  padding: 20px;
}
.stat-row { margin-bottom: 16px; }
.stat-item {
  display: flex;
  align-items: center;
  gap: 16px;
}
.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: #fff;
}
.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: var(--q-text-primary);
}
.stat-label {
  color: var(--q-text-secondary);
  font-size: 14px;
}
.server-res-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
.res-progress {
  margin-bottom: 8px;
}
.res-label {
  font-size: 13px;
  color: var(--q-text-secondary);
  margin-bottom: 4px;
}
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 24px;
  h3 { margin: 0; }
}
</style>
