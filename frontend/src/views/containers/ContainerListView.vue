<template>
  <div class="container-list">
    <div class="page-header">
      <h2>{{ $t('nav.containers') }}</h2>
      <router-link to="/containers/create">
        <el-button type="primary">{{ $t('container.createContainer') }}</el-button>
      </router-link>
    </div>

    <div class="toolbar">
      <el-select v-model="selectedServer" :placeholder="$t('server.selectServer')" clearable
        @change="handleServerChange">
        <el-option v-for="s in serverStore.servers" :key="s.id" :label="s.name" :value="s.id" />
      </el-select>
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
            @switch-mode="handleSwitchMode"
            @adjust-resources="handleAdjustResources"
            @do-copy="handleCopy"
            @do-migrate="handleMigrate"
           />
        </el-col>
      </el-row>
      <el-empty v-else :description="$t('container.noContainers')" />
    </div>

    <!-- Delete Dialog -->
    <el-dialog v-model="deleteVisible" :title="$t('common.confirmDelete')" width="400px">
      <p>{{ $t('container.deleteConfirm') }}</p>
      <template #footer>
        <el-button @click="deleteVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="danger" @click="doDelete" :loading="deleting">
          {{ $t('common.confirm') }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Start Dialog -->
    <el-dialog v-model="startVisible" :title="$t('container.startComputeTitle')" width="400px">
      <el-form :model="startForm" label-width="100px">
        <el-form-item :label="$t('common.cpu')">
          <el-input-number v-model="startForm.cpu_limit" :min="1" :max="64" />
        </el-form-item>
        <el-form-item :label="$t('common.memory') + ' (GB)'">
          <el-input-number v-model="startForm.memory_gb" :min="1" :max="512" />
        </el-form-item>
        <el-form-item :label="$t('container.mode')">
          <el-radio-group v-model="startForm.mode">
            <el-radio value="compute">{{ $t('container.modeMap.compute') }}</el-radio>
            <el-radio value="file_transfer">{{ $t('container.modeMap.file_transfer') }}</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="startVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="doStart" :loading="starting">{{ $t('container.start') }}</el-button>
      </template>
    </el-dialog>

    <!-- Switch Mode / Adjust Resources Dialog -->
    <el-dialog v-model="switchModeVisible" :title="$t('container.adjustResources')" width="400px">
      <el-form :model="switchModeForm" label-width="100px">
        <el-form-item :label="$t('common.cpu')">
          <el-input-number v-model="switchModeForm.cpu_limit" :min="1" :max="64" />
        </el-form-item>
        <el-form-item :label="$t('common.memory') + ' (GB)'">
          <el-input-number v-model="switchModeForm.memory_gb" :min="1" :max="512" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="switchModeVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="doSwitchMode" :loading="switching">{{ $t('common.confirm') }}</el-button>
      </template>
    </el-dialog>

    <!-- Detail Drawer -->
    <el-drawer v-model="detailVisible" :title="detailContainer?.name" size="500px">
      <template v-if="detailContainer">
        <el-descriptions :column="1" border>
          <el-descriptions-item :label="$t('common.status')">
            <el-tag :type="detailContainer.status === 'running' ? 'success' : 'danger'" size="small">
              {{ detailContainer.status }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item :label="$t('container.image')">{{ detailContainer.image }}</el-descriptions-item>
          <el-descriptions-item :label="$t('container.server')">{{ detailContainer.server_name }}</el-descriptions-item>
          <el-descriptions-item :label="$t('common.cpu')">{{ detailContainer.cpu_limit }} {{ $t('common.core') }}</el-descriptions-item>
          <el-descriptions-item :label="$t('common.memory')">{{ formatMemory(detailContainer.memory_limit) }}</el-descriptions-item>
          <el-descriptions-item :label="$t('container.ip')">{{ detailContainer.ip }}</el-descriptions-item>
        </el-descriptions>
      </template>
    </el-drawer>

    <!-- Copy/Migrate Dialog -->
    <el-dialog v-model="transferVisible" append-to="body" :title="transferType === 'copy' ? $t('container.copyToServer') : $t('container.migrateToServer')" width="480px">
      <el-form :model="transferForm" label-width="120px">
        <el-form-item :label="$t('container.sourceServer')">
          <el-input :value="transferSource?.server_name" disabled />
        </el-form-item>
        <el-form-item :label="$t('container.targetServer')" prop="target_server_id">
          <el-select v-model="transferForm.target_server_id" style="width: 100%" :placeholder="transferTargetServers.length ? $t('container.selectServer') : $t('container.noTargetServer')">
            <el-option v-for="s in transferTargetServers" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item :label="$t('container.displayName')">
          <el-input v-model="transferForm.display_name" :placeholder="$t('container.displayNameOptional')" />
        </el-form-item>
      </el-form>
      <el-alert v-if="!transferTargetServers.length" type="info" :closable="false" style="margin-bottom: 16px">
        {{ $t('container.noTargetServerTip') }}
      </el-alert>
      <el-alert v-else-if="transferType === 'migrate'" type="warning" :closable="false" style="margin-bottom: 16px">
        {{ $t('container.migrateWarning') }}
      </el-alert>
      <template #footer>
        <el-button @click="transferVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button :type="transferType === 'copy' ? 'primary' : 'warning'" @click="doTransfer" :loading="transferting" :disabled="!transferTargetServers.length">
          {{ transferType === 'copy' ? $t('container.copyToServer') : $t('container.migrateToServer') }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { useContainerStore } from '@/stores/container'
import { useServerStore } from '@/stores/server'
import { useUserStore } from '@/stores/user'
import { startContainer, stopContainer, restartContainer, deleteContainer, switchContainerMode, adjustContainerResources, copyContainer, migrateContainer } from '@/api/container'
import { usePolling } from '@/composables/usePolling'
import ContainerCard from '@/components/container/ContainerCard.vue'
import { serverNum } from '@/utils/sort'

const { t } = useI18n()
const containerStore = useContainerStore()
const serverStore = useServerStore()
const userStore = useUserStore()

const sortedContainers = computed(() =>
  [...containerStore.containers].sort((a, b) => serverNum(a.server_name) - serverNum(b.server_name))
)

function formatMemory(bytes) {
  if (!bytes) return '-'
  const gb = bytes / (1024 * 1024 * 1024)
  return gb >= 1 ? `${Math.round(gb)} GB` : `${Math.round(bytes / (1024 * 1024))} MB`
}

const selectedServer = ref(null)
const deleteVisible = ref(false)
const deleteTarget = ref(null)
const deleting = ref(false)
const detailVisible = ref(false)
const detailContainer = ref(null)
const startVisible = ref(false)
const startTarget = ref(null)
const starting = ref(false)
const startForm = ref({ cpu_limit: 2, memory_gb: 4, mode: 'compute' })
const switchModeVisible = ref(false)
const switchModeTarget = ref(null)
const switching = ref(false)
const switchModeForm = ref({ cpu_limit: 2, memory_gb: 4 })

function handleServerChange(val) {
  containerStore.fetchContainers(val)
}

function handleStart(container, mode = 'compute') {
  startTarget.value = container
  startForm.value = {
    cpu_limit: container.cpu_limit || 2,
    memory_gb: container.memory_limit ? Math.max(1, Math.round(container.memory_limit / (1024 * 1024 * 1024))) : 4,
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
    ElMessage.success(t('common.success'))
    startVisible.value = false
    containerStore.fetchContainers(selectedServer.value)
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
    containerStore.fetchContainers(selectedServer.value)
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
    containerStore.fetchContainers(selectedServer.value)
  } catch (e) {
    ElMessage.error(t('common.error'))
  }
}

async function handleSwitchMode(container, mode) {
  if (mode === 'file_transfer') {
    try {
      await switchContainerMode(container.id, { mode })
      ElMessage.success(t('common.success'))
      containerStore.fetchContainers(selectedServer.value)
    } catch (e) {
      ElMessage.error(t('common.error'))
    }
  } else {
    switchModeTarget.value = container
    switchModeForm.value = {
      cpu_limit: container.cpu_limit || 2,
      memory_gb: container.memory_limit ? Math.max(1, Math.round(container.memory_limit / (1024 * 1024 * 1024))) : 4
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
    containerStore.fetchContainers(selectedServer.value)
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    switching.value = false
  }
}

async function handleAdjustResources(container) {
  switchModeTarget.value = container
  switchModeForm.value = {
    cpu_limit: container.cpu_limit || 2,
    memory_gb: container.memory_limit ? Math.max(1, Math.round(container.memory_limit / (1024 * 1024 * 1024))) : 4
  }
  switchModeVisible.value = true
}

function confirmDelete(container) {
  deleteTarget.value = container
  deleteVisible.value = true
}

async function doDelete() {
  deleting.value = true
  try {
    await deleteContainer(deleteTarget.value.id)
    ElMessage.success(t('common.success'))
    deleteVisible.value = false
    containerStore.fetchContainers(selectedServer.value)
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

const transferVisible = ref(false)
const transferType = ref('copy')
const transferSource = ref(null)
const transferting = ref(false)
const transferForm = ref({ target_server_id: null, display_name: '' })

const transferTargetServers = computed(() => {
  if (!transferSource.value) return []
  const myServerIds = new Set(containerStore.containers.map(c => c.server_id))
  return serverStore.servers.filter(s =>
    s.status === 'online' &&
    s.id !== transferSource.value.server_id &&
    userStore.accessibleServerIds.includes(s.id) &&
    !myServerIds.has(s.id)
  )
})

function handleCopy(container) {
  console.log('[Moss] List handleCopy called')
  transferType.value = 'copy'
  transferSource.value = container
  transferForm.value = { target_server_id: null, display_name: '' }
  transferVisible.value = true
  console.log('[Moss] transferVisible =', transferVisible.value)
}

function handleMigrate(container) {
  console.log('[Moss] List handleMigrate called')
  transferType.value = 'migrate'
  transferSource.value = container
  transferForm.value = { target_server_id: null, display_name: '' }
  transferVisible.value = true
  console.log('[Moss] transferVisible =', transferVisible.value)
}

async function doTransfer() {
  if (!transferForm.value.target_server_id) {
    ElMessage.error(t('container.selectServer'))
    return
  }
  transferting.value = true
  try {
    const payload = {
      target_server_id: transferForm.value.target_server_id,
      display_name: transferForm.value.display_name || null
    }
    if (transferType.value === 'copy') {
      await copyContainer(transferSource.value.id, payload)
      ElMessage.success(t('container.copyRequested'))
    } else {
      const sourceId = transferSource.value.id
      await migrateContainer(sourceId, payload)
      ElMessage.success(t('container.migrateRequested'))
    }
    transferVisible.value = false
    containerStore.fetchContainers(selectedServer.value)
  } catch (e) {
    const detail = e.response?.data?.detail || t('common.error')
    ElMessage.error(detail)
  } finally {
    transferting.value = false
  }
}

onMounted(() => {
  serverStore.fetchServers()
  containerStore.fetchContainers()
})

usePolling(() => {
  containerStore.fetchContainers(selectedServer.value)
}, 10000)
</script>

<style lang="scss" scoped>
.container-list {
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
.toolbar {
  margin-bottom: 16px;
}
</style>
