<template>
  <div class="container-management">
    <div class="page-header">
      <h2>{{ $t('nav.containerMgmt') }}</h2>
    </div>

    <div class="toolbar">
      <el-select v-model="selectedServer" :placeholder="$t('admin.allServers')" clearable @change="fetchContainers">
        <el-option v-for="s in servers" :key="s.id" :label="s.name" :value="s.id" />
      </el-select>
    </div>

    <div v-loading="loading">
      <el-collapse v-model="activeServers">
        <el-collapse-item v-for="group in containerGroups" :key="group.server.id"
          :name="group.server.id" :title="`${group.server.name} (${group.containers.length})`">
          <el-table :data="group.containers" stripe size="small">
            <el-table-column prop="id" label="ID" width="80" />
            <el-table-column prop="container_name" :label="$t('container.containerName')" />
            <el-table-column prop="status" :label="$t('common.status')" width="100">
              <template #default="{ row }">
                <el-tag :type="containerStatusType(row.status)" size="small">{{ row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column :label="$t('container.mode')" width="120">
              <template #default="{ row }">
                <el-tag v-if="row.status === 'running'" size="small" :type="row.mode === 'compute' ? 'success' : 'warning'">
                  {{ $t(`container.modeMap.${row.mode}`) }}
                </el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column prop="cpu_limit" :label="$t('common.cpu')" width="80" />
            <el-table-column :label="$t('common.memory')" width="100">
              <template #default="{ row }">{{ formatMemory(row.memory_limit) }}</template>
            </el-table-column>
            <el-table-column :label="$t('common.action')" width="420">
              <template #default="{ row }">
                <template v-if="row.status === 'stopped'">
                  <el-button size="small" type="success" @click="start(row, 'compute')">
                    {{ $t('container.startCompute') }}
                  </el-button>
                  <el-button size="small" type="primary" @click="start(row, 'file_transfer')">
                    {{ $t('container.startTransfer') }}
                  </el-button>
                </template>
                <template v-if="row.status === 'running'">
                  <el-button size="small" type="warning" @click="stop(row)">
                    {{ $t('container.stop') }}
                  </el-button>
                  <el-button size="small" type="info" @click="restart(row)">
                    {{ $t('admin.restart') }}
                  </el-button>
                  <el-dropdown trigger="click" @command="(mode) => switchMode(row, mode)" style="margin-left: 4px">
                    <el-button size="small" type="default">
                      {{ $t('container.switchToCompute') }} <el-icon class="el-icon--right"><ArrowDown /></el-icon>
                    </el-button>
                    <template #dropdown>
                      <el-dropdown-menu>
                        <el-dropdown-item :disabled="row.mode === 'compute'" command="compute">
                          {{ $t('container.switchToCompute') }}
                        </el-dropdown-item>
                        <el-dropdown-item :disabled="row.mode === 'file_transfer'" command="file_transfer">
                          {{ $t('container.switchToFileTransfer') }}
                        </el-dropdown-item>
                      </el-dropdown-menu>
                    </template>
                  </el-dropdown>
                  <el-button v-if="row.mode === 'compute'" size="small" type="primary" @click="openAdjust(row)">
                    {{ $t('container.adjustResources') }}
                  </el-button>
                </template>
                <el-button size="small" type="danger" @click="confirmDelete(row)">
                  {{ $t('common.delete') }}
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-collapse-item>
      </el-collapse>
      <el-empty v-if="!loading && containerGroups.length === 0" />
    </div>

    <!-- Start Dialog -->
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

    <!-- Delete Dialog -->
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
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'
import { getAdminContainers, getServers, forceStopContainer, forceDeleteContainer } from '@/api/admin'
import { serverNum } from '@/utils/sort'
import { startContainer, restartContainer, switchContainerMode, adjustContainerResources } from '@/api/container'

const { t } = useI18n()

const loading = ref(false)
const servers = ref([])
const containers = ref([])
const selectedServer = ref(null)
const activeServers = ref([])
const startVisible = ref(false)
const startTarget = ref(null)
const starting = ref(false)
const startForm = ref({ cpu_limit: 2, memory_gb: 4, mode: 'compute' })
const switchModeVisible = ref(false)
const switchModeTarget = ref(null)
const switching = ref(false)
const switchModeForm = ref({ cpu_limit: 2, memory_gb: 4 })
const adjustVisible = ref(false)
const adjustTarget = ref(null)
const adjusting = ref(false)
const adjustForm = ref({ cpu_limit: 2, memory_gb: 4 })
const deleteVisible = ref(false)
const deleteTarget = ref(null)
const deleting = ref(false)
const deleteConfirmText = ref('')

const containerGroups = computed(() => {
  const map = {}
  for (const c of containers.value) {
    const sid = c.server_id
    if (!map[sid]) {
      const server = servers.value.find(s => s.id === sid) || { id: sid, name: `Server ${sid}` }
      map[sid] = { server, containers: [] }
    }
    map[sid].containers.push(c)
  }
  return Object.values(map).sort((a, b) => serverNum(a.server.name) - serverNum(b.server.name))
})

function containerStatusType(status) {
  const map = { running: 'success', stopped: 'danger', creating: 'warning', error: 'danger', deleting: 'info' }
  return map[status] || 'info'
}

function formatMemory(bytes) {
  if (!bytes) return '-'
  const gb = bytes / (1024 * 1024 * 1024)
  return gb >= 1 ? `${Math.round(gb)} GB` : `${Math.round(bytes / (1024 * 1024))} MB`
}

async function fetchServers() {
  try {
    const res = await getServers()
    const list = res.data.items || res.data
    servers.value = [...list].sort((a, b) => serverNum(a.name) - serverNum(b.name))
    activeServers.value = servers.value.map(s => s.id)
  } catch (e) { /* ignore */ }
}

async function fetchContainers() {
  loading.value = true
  try {
    const params = selectedServer.value ? { server_id: selectedServer.value } : {}
    const res = await getAdminContainers(params)
    containers.value = res.data.items || res.data
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    loading.value = false
  }
}

function start(row, mode = 'compute') {
  startTarget.value = row
  startForm.value = {
    cpu_limit: row.cpu_limit || 2,
    memory_gb: row.memory_limit ? Math.round(row.memory_limit / (1024 * 1024 * 1024)) : 4,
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
    fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    starting.value = false
  }
}

async function stop(row) {
  try {
    await forceStopContainer(row.id)
    ElMessage.success(t('common.success'))
    fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  }
}

async function restart(row) {
  try {
    await restartContainer(row.id, {
      cpu_limit: row.cpu_limit || 2,
      memory_limit: row.memory_limit || (4 * 1024 * 1024 * 1024)
    })
    ElMessage.success(t('common.success'))
    fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  }
}

async function switchMode(row, mode) {
  if (mode === 'file_transfer') {
    try {
      await switchContainerMode(row.id, { mode })
      ElMessage.success(t('common.success'))
      fetchContainers()
    } catch (e) {
      ElMessage.error(t('common.error'))
    }
  } else {
    switchModeTarget.value = row
    switchModeForm.value = {
      cpu_limit: row.cpu_limit || 2,
      memory_gb: row.memory_limit ? Math.round(row.memory_limit / (1024 * 1024 * 1024)) : 4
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
    fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    switching.value = false
  }
}

function openAdjust(row) {
  adjustTarget.value = row
  adjustForm.value = {
    cpu_limit: row.cpu_limit || 2,
    memory_gb: row.memory_limit ? Math.round(row.memory_limit / (1024 * 1024 * 1024)) : 4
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
    fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    adjusting.value = false
  }
}

function confirmDelete(row) {
  deleteTarget.value = row
  deleteConfirmText.value = ''
  deleteVisible.value = true
}

async function doDelete() {
  if (deleteConfirmText.value !== 'DELETE') return
  deleting.value = true
  try {
    await forceDeleteContainer(deleteTarget.value.id)
    ElMessage.success(t('container.deleteRequested'))
    deleteVisible.value = false
    fetchContainers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    deleting.value = false
  }
}

onMounted(() => {
  fetchServers()
  fetchContainers()
})
</script>

<style lang="scss" scoped>
.container-management {
  padding: 20px;
}
.page-header {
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
