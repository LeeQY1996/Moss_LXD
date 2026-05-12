<template>
  <el-card class="server-card" :class="{ online: server.status === 'online' }" shadow="hover"
    @click="$emit('select', server)">
    <div class="server-header">
      <span class="server-name">{{ server.name }}</span>
      <el-tag :type="server.status === 'online' ? 'success' : 'danger'" size="small">
        {{ server.status }}
      </el-tag>
    </div>
    <div class="server-info">
      <span class="server-ip">{{ server.host }}</span>
      <span class="container-count">
        {{ server.container_count || 0 }} {{ $t('dashboard.containers') }}
      </span>
    </div>
    <div class="server-resources" v-if="server.status === 'online'">
      <div class="resource-item">
        <span>CPU</span>
        <el-progress :percentage="cpuPercent" :stroke-width="8" :color="'#409eff'" />
      </div>
      <div class="resource-item">
        <span>{{ $t('dashboard.memory') }}</span>
        <el-progress :percentage="memPercent" :stroke-width="8" :color="'#67c23a'" />
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  server: { type: Object, required: true }
})
defineEmits(['select'])

const cpuPercent = computed(() => {
  const s = props.server
  const total = (s.cpu_total || 0) - (s.cpu_reserve || 0)
  if (!total) return 0
  return Math.min(100, Math.round(((s.cpu_allocated || 0) / total) * 100))
})

const memPercent = computed(() => {
  const s = props.server
  const total = (s.memory_total || 0) - (s.memory_reserve || 0)
  if (!total) return 0
  return Math.min(100, Math.round(((s.memory_allocated || 0) / total) * 100))
})
</script>

<style lang="scss" scoped>
.server-card {
  cursor: pointer;
  background: var(--q-bg-card);
  border: 1px solid var(--q-border);
  transition: all 0.3s;
  &:hover {
    border-color: var(--q-border-hover);
  }
  &.online {
    border-color: #409eff33;
    &:hover {
      border-color: #409eff66;
      box-shadow: 0 0 15px #409eff22;
    }
  }
}
.server-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
.server-name {
  font-size: 16px;
  font-weight: 600;
  color: var(--q-text-primary);
}
.server-info {
  display: flex;
  justify-content: space-between;
  margin-bottom: 16px;
  color: var(--q-text-secondary);
  font-size: 13px;
}
.server-resources {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.resource-item {
  display: flex;
  align-items: center;
  gap: 12px;
  span {
    color: var(--q-text-secondary);
    font-size: 12px;
    width: 60px;
  }
  :deep(.el-progress) {
    flex: 1;
  }
}
</style>
