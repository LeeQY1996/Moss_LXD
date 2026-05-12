<template>
  <el-card class="container-card" shadow="hover">
    <div class="container-header" @click="$emit('detail', container)">
      <span class="container-name">{{ container.display_name || container.container_name }}</span>
      <el-tag :type="statusType" size="small">{{ container.status }}</el-tag>
    </div>
    <div class="container-info" @click="$emit('detail', container)">
      <div class="info-row">
        <span class="label">{{ $t('container.image') }}</span>
        <span>{{ container.image || '-' }}</span>
      </div>
      <div class="info-row">
        <span class="label">{{ $t('container.server') }}</span>
        <span>{{ container.server_name || '-' }}</span>
      </div>
      <div class="info-row" v-if="container.status === 'running'">
        <span class="label">{{ $t('container.mode') }}</span>
        <el-tag size="small" :type="container.mode === 'compute' ? 'success' : 'warning'">
          {{ $t(`container.modeMap.${container.mode}`) }}
        </el-tag>
      </div>
      <div class="info-row" v-if="container.status === 'running'">
        <span class="label">{{ $t('common.cpu') }}</span>
        <span>{{ container.cpu_limit || '-' }} {{ $t('common.core') }}</span>
      </div>
      <div class="info-row" v-if="container.status === 'running'">
        <span class="label">{{ $t('common.memory') }}</span>
        <span>{{ formatMemory(container.memory_limit) }}</span>
      </div>
    </div>
    <div class="container-actions">
      <template v-if="container.status === 'stopped'">
        <el-button size="small" type="success" @click="$emit('start', container, 'compute')">
          {{ $t('container.startCompute') }}
        </el-button>
        <el-button size="small" type="primary" @click="$emit('start', container, 'file_transfer')">
          {{ $t('container.startTransfer') }}
        </el-button>
        <el-button size="small" @click="handleCopy">
          {{ $t('container.copyToServer') }}
        </el-button>
        <el-button size="small" type="warning" @click="handleMigrate">
          {{ $t('container.migrateToServer') }}
        </el-button>
      </template>
      <template v-if="container.status === 'running'">
        <el-button size="small" type="warning" @click="$emit('stop', container)">
          {{ $t('container.stop') }}
        </el-button>
        <el-button size="small" type="info" @click="$emit('restart', container)">
          {{ $t('container.restart') }}
        </el-button>
        <el-dropdown v-if="container.status === 'running'" trigger="click" @command="handleModeSwitch" style="margin-left: 4px">
          <el-button size="small" type="default">
            {{ $t('container.switchToCompute') }} <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item :disabled="container.mode === 'compute'" command="compute">
                {{ $t('container.switchToCompute') }}
              </el-dropdown-item>
              <el-dropdown-item :disabled="container.mode === 'file_transfer'" command="file_transfer">
                {{ $t('container.switchToFileTransfer') }}
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <el-button v-if="container.status === 'running' && container.mode === 'compute'" size="small" type="primary" @click="$emit('adjustResources', container)">
          {{ $t('container.adjustResources') }}
        </el-button>
      </template>
      <el-button size="small" type="danger" @click="$emit('delete', container)">
        {{ $t('common.delete') }}
      </el-button>
    </div>
  </el-card>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  container: { type: Object, required: true }
})

const emit = defineEmits(['start', 'stop', 'restart', 'delete', 'detail', 'switchMode', 'adjustResources', 'doCopy', 'doMigrate'])

function handleCopy() {
  console.log('[Moss] emit type:', typeof emit, 'emit fn:', emit)
  const result = emit('doCopy', props.container)
  console.log('[Moss] emit doCopy returned:', result)
}

function handleMigrate() {
  emit('doMigrate', props.container)
}

function handleModeSwitch(mode) {
  emit('switchMode', props.container, mode)
}

function formatMemory(bytes) {
  if (!bytes) return '-'
  const gb = bytes / (1024 * 1024 * 1024)
  return gb >= 1 ? `${Math.round(gb)} GB` : `${Math.round(bytes / (1024 * 1024))} MB`
}

const statusType = computed(() => {
  const map = { running: 'success', stopped: 'danger', creating: 'warning', error: 'danger', deleting: 'info', copying: 'warning', migrating: 'warning' }
  return map[props.container.status] || 'info'
})
</script>

<style lang="scss" scoped>
.container-card {
  background: var(--q-bg-card);
  border: 1px solid var(--q-border);
  transition: all 0.3s;
  &:hover {
    border-color: var(--q-border-hover);
  }
}
.container-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  cursor: pointer;
  margin-bottom: 12px;
}
.container-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--q-text-primary);
}
.container-info {
  cursor: pointer;
  margin-bottom: 16px;
}
.info-row {
  display: flex;
  justify-content: space-between;
  padding: 4px 0;
  color: var(--q-text-secondary);
  font-size: 13px;
  .label {
    color: var(--q-text-muted);
  }
}
.container-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  align-items: center;
}
</style>
