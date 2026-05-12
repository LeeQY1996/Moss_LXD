<template>
  <div class="operation-log">
    <div class="page-header">
      <h2>{{ $t('admin.operationLogs') }}</h2>
    </div>

    <div class="toolbar">
      <el-select v-model="filterAction" :placeholder="$t('admin.actionType')" clearable @change="fetchLogs" style="width: 200px; margin-right: 8px">
        <el-option v-for="a in actionOptions" :key="a" :label="a" :value="a" />
      </el-select>
      <el-input-number v-model="filterUserId" :placeholder="$t('admin.userId')" clearable controls-position="right" style="width: 150px; margin-right: 8px" @change="fetchLogs" />
    </div>

    <el-table :data="logs" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="user_id" :label="$t('auth.username')" width="100" />
      <el-table-column prop="action" :label="$t('admin.actionType')" width="150">
        <template #default="{ row }">
          <el-tag size="small">{{ row.action }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="target_type" :label="$t('admin.targetType')" width="100" />
      <el-table-column prop="target_id" :label="$t('admin.targetId')" width="80" />
      <el-table-column prop="detail" :label="$t('admin.detail')" show-overflow-tooltip />
      <el-table-column prop="ip_address" :label="$t('admin.ipAddress')" width="140" />
      <el-table-column prop="created_at" :label="$t('common.createdAt')" width="180">
        <template #default="{ row }">
          {{ formatTime(row.created_at) }}
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrapper">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :page-sizes="[20, 50, 100]"
        :total="total"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchLogs"
        @current-change="fetchLogs"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { getOperationLogs } from '@/api/admin'
import { formatTime } from '@/utils/format'

const { t } = useI18n()

const loading = ref(false)
const logs = ref([])
const filterAction = ref('')
const filterUserId = ref(null)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

const actionOptions = [
  'approve_user', 'reject_user', 'disable_user', 'enable_user',
  'create_user', 'delete_user', 'reset_password', 'update_user',
  'create_container', 'start_container', 'stop_container', 'delete_container',
  'create_server', 'update_server', 'login', 'register'
]

async function fetchLogs() {
  loading.value = true
  try {
    const params = {
      limit: pageSize.value,
      offset: (currentPage.value - 1) * pageSize.value
    }
    if (filterAction.value) params.action = filterAction.value
    if (filterUserId.value) params.user_id = filterUserId.value
    const res = await getOperationLogs(params)
    logs.value = res.data.items || res.data
    if (logs.value.length < pageSize.value) {
      total.value = (currentPage.value - 1) * pageSize.value + logs.value.length
    } else {
      total.value = currentPage.value * pageSize.value + 1
    }
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchLogs()
})
</script>

<style lang="scss" scoped>
.operation-log {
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
  display: flex;
  align-items: center;
}
.pagination-wrapper {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>
