<template>
  <div class="server-list">
    <div class="page-header">
      <h2>{{ $t('nav.servers') }}</h2>
    </div>

    <div v-loading="serverStore.loading">
      <el-row :gutter="20" v-if="serverStore.servers.length">
        <el-col :xs="24" :sm="12" :lg="8" v-for="server in serverStore.servers" :key="server.id">
          <ServerCard :server="server" @select="selectServer" />
        </el-col>
      </el-row>
      <el-empty v-else :description="$t('server.noServers')" />
    </div>

    <el-drawer v-model="drawerVisible" :title="selectedServer?.name" size="500px">
      <template v-if="selectedServer">
        <div class="server-detail-info">
          <div class="info-item">
            <span class="label">IP</span>
            <span>{{ selectedServer.ip }}</span>
          </div>
          <div class="info-item">
            <span class="label">{{ $t('common.status') }}</span>
            <el-tag :type="selectedServer.status === 'online' ? 'success' : 'danger'" size="small">
              {{ selectedServer.status }}
            </el-tag>
          </div>
          <div class="info-item">
            <span class="label">{{ $t('dashboard.containers') }}</span>
            <span>{{ selectedServer.container_count || 0 }}</span>
          </div>
        </div>
        <el-divider />
        <h4>{{ $t('nav.containers') }}</h4>
        <el-table :data="selectedServer.containers || []" stripe size="small">
          <el-table-column prop="name" :label="$t('container.containerName')" />
          <el-table-column prop="status" :label="$t('common.status')" width="100">
            <template #default="{ row }">
              <el-tag :type="row.status === 'running' ? 'success' : 'danger'" size="small">
                {{ row.status }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useServerStore } from '@/stores/server'
import { usePolling } from '@/composables/usePolling'
import ServerCard from '@/components/server/ServerCard.vue'

const serverStore = useServerStore()
const drawerVisible = ref(false)
const selectedServer = ref(null)

function selectServer(server) {
  selectedServer.value = server
  drawerVisible.value = true
}

onMounted(() => {
  serverStore.fetchServers()
})

usePolling(() => serverStore.fetchServers(), 10000)
</script>

<style lang="scss" scoped>
.server-list {
  padding: 20px;
}
.page-header {
  margin-bottom: 20px;
  h2 {
    color: var(--q-text-primary);
    margin: 0;
  }
}
.server-detail-info {
  .info-item {
    display: flex;
    justify-content: space-between;
    padding: 8px 0;
    color: var(--q-text-primary);
    .label {
      color: var(--q-text-secondary);
    }
  }
}
</style>
