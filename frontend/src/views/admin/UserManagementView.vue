<template>
  <div class="user-management">
    <div class="page-header">
      <h2>{{ $t('admin.users') }}</h2>
    </div>

    <el-tabs v-model="activeTab" @tab-change="handleTabChange">
      <el-tab-pane :label="$t('admin.allUsers')" name="active">
        <div class="toolbar">
          <el-input v-model="searchQuery" :placeholder="$t('common.search')" clearable
            prefix-icon="Search" @input="handleSearch" style="width: 300px" />
        </div>
        <el-table :data="users" v-loading="loading" stripe>
          <el-table-column prop="id" label="ID" width="80" />
          <el-table-column prop="username" :label="$t('auth.username')" />
          <el-table-column prop="real_name" :label="$t('auth.realName')" />
          <el-table-column prop="email" :label="$t('auth.email')" />
          <el-table-column prop="role" :label="$t('admin.role')" width="100">
            <template #default="{ row }">
              <el-tag :type="row.role === 'admin' ? 'success' : 'info'" size="small">
                {{ row.role }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status" :label="$t('admin.status')" width="100">
            <template #default="{ row }">
              <el-tag :type="statusType(row.status)" size="small">
                {{ row.status }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="port_ssh" :label="$t('admin.portSSH')" width="100" />
          <el-table-column prop="port_jupyter" :label="$t('admin.portJupyter')" width="120" />
          <el-table-column :label="$t('admin.actions')" width="180" fixed="right">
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
        <div class="pagination-wrapper">
          <el-pagination
            v-model:current-page="currentPage"
            v-model:page-size="pageSize"
            :page-sizes="[10, 20, 50]"
            :total="total"
            layout="total, sizes, prev, pager, next"
            @size-change="fetchUsers"
            @current-change="fetchUsers"
          />
        </div>
      </el-tab-pane>

      <el-tab-pane :label="$t('admin.pendingUsers')" name="pending">
        <el-table :data="pendingUsers" v-loading="loadingPending" stripe>
          <el-table-column prop="id" label="ID" width="80" />
          <el-table-column prop="username" :label="$t('auth.username')" />
          <el-table-column prop="real_name" :label="$t('auth.realName')" />
          <el-table-column prop="email" :label="$t('auth.email')" />
          <el-table-column :label="$t('admin.actions')" width="200">
            <template #default="{ row }">
              <el-button size="small" type="success" @click="approveUser(row)">
                {{ $t('admin.approve') }}
              </el-button>
              <el-button size="small" type="danger" @click="rejectUser(row)">
                {{ $t('admin.reject') }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- Edit Dialog -->
    <el-dialog v-model="editVisible" :title="$t('admin.editUser')" width="600px">
      <el-form :model="editForm" label-width="120px">
        <el-form-item :label="$t('auth.username')">
          <el-input v-model="editForm.username" disabled />
        </el-form-item>
        <el-form-item :label="$t('auth.realName')">
          <el-input v-model="editForm.real_name" />
        </el-form-item>
        <el-form-item :label="$t('auth.email')">
          <el-input v-model="editForm.email" />
        </el-form-item>
        <el-form-item :label="$t('admin.role')">
          <el-select v-model="editForm.role" style="width: 100%">
            <el-option label="admin" value="admin" />
            <el-option label="user" value="user" />
          </el-select>
        </el-form-item>
        <el-form-item :label="$t('admin.status')">
          <el-select v-model="editForm.status" style="width: 100%">
            <el-option label="approved" value="approved" />
            <el-option label="pending" value="pending" />
            <el-option label="rejected" value="rejected" />
            <el-option label="disabled" value="disabled" />
            <el-option label="locked" value="locked" />
          </el-select>
        </el-form-item>
        <el-form-item :label="$t('admin.portSSH')">
          <el-input-number v-model="editForm.port_ssh" :min="1" :max="65535" />
        </el-form-item>
        <el-form-item :label="$t('admin.portJupyter')">
          <el-input-number v-model="editForm.port_jupyter" :min="1" :max="65535" />
        </el-form-item>
        <el-form-item :label="$t('admin.accessibleServers')">
          <el-checkbox-group v-model="editForm.server_ids">
            <el-checkbox v-for="s in availableServers" :key="s.id" :label="s.id">
              {{ s.name }}
            </el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="saveEdit" :loading="saving">
          {{ $t('common.confirm') }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Approve Dialog -->
    <el-dialog v-model="approveVisible" :title="$t('admin.approveTitle')" width="500px">
      <el-form :model="approveForm" label-width="140px">
        <el-form-item :label="$t('admin.portSSH')">
          <el-input-number v-model="approveForm.port_ssh" :min="1" :max="65535" style="width: 100%" />
        </el-form-item>
        <el-form-item :label="$t('admin.portJupyter')">
          <el-input-number v-model="approveForm.port_jupyter" :min="1" :max="65535" style="width: 100%" />
        </el-form-item>
        <el-form-item :label="$t('admin.accessibleServers')">
          <el-checkbox-group v-model="approveForm.server_ids">
            <el-checkbox v-for="s in availableServers" :key="s.id" :label="s.id">
              {{ s.name }}
            </el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="approveVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="success" @click="doApprove" :loading="approving">
          {{ $t('admin.approve') }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Reject Dialog -->
    <el-dialog v-model="rejectVisible" :title="$t('admin.rejectTitle')" width="400px">
      <el-form :model="rejectForm" label-width="100px">
        <el-form-item :label="$t('admin.rejectReason')">
          <el-input v-model="rejectForm.reason" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rejectVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="danger" @click="doReject" :loading="rejecting">
          {{ $t('admin.reject') }}
        </el-button>
      </template>
    </el-dialog>

    <!-- Delete Dialog -->
    <el-dialog v-model="deleteVisible" :title="$t('common.confirmDelete')" width="400px">
      <p>{{ $t('admin.deleteUserConfirm') }}</p>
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
import { getUsers, updateUser, deleteUser, approveUser as apiApprove, rejectUser as apiReject, getServers } from '@/api/admin'
import { sortServers } from '@/utils/sort'

const { t } = useI18n()

const activeTab = ref('active')
const searchQuery = ref('')
const loading = ref(false)
const loadingPending = ref(false)
const users = ref([])
const pendingUsers = ref([])
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

const editVisible = ref(false)
const editForm = ref({})
const saving = ref(false)
const approveVisible = ref(false)
const approveTarget = ref(null)
const approving = ref(false)
const approveForm = ref({ port_ssh: 20000, port_jupyter: 30000, server_ids: [] })
const rejectVisible = ref(false)
const rejectTarget = ref(null)
const rejecting = ref(false)
const rejectForm = ref({ reason: '' })
const deleteVisible = ref(false)
const deleteTarget = ref(null)
const deleting = ref(false)
const availableServers = ref([])

function statusType(status) {
  const map = { approved: 'success', pending: 'warning', rejected: 'danger', disabled: 'info', locked: 'info' }
  return map[status] || 'info'
}

async function fetchUsers() {
  loading.value = true
  try {
    const res = await getUsers({ status: 'approved', search: searchQuery.value, page: currentPage.value, page_size: pageSize.value })
    users.value = res.data.items || res.data
    total.value = res.data.total || users.value.length
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    loading.value = false
  }
}

async function fetchPendingUsers() {
  loadingPending.value = true
  try {
    const res = await getUsers({ status: 'pending' })
    pendingUsers.value = res.data.items || res.data
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    loadingPending.value = false
  }
}

async function fetchServers() {
  try {
    const res = await getServers()
    availableServers.value = sortServers(res.data.items || res.data)
  } catch (e) { /* ignore */ }
}

function handleTabChange(tab) {
  if (tab === 'active') fetchUsers()
  else fetchPendingUsers()
}

function handleSearch() {
  currentPage.value = 1
  fetchUsers()
}

function openEdit(row) {
  editForm.value = { ...row, server_ids: row.server_ids || [] }
  editVisible.value = true
}

async function saveEdit() {
  saving.value = true
  try {
    const payload = {
      real_name: editForm.value.real_name,
      port_ssh: editForm.value.port_ssh,
      port_jupyter: editForm.value.port_jupyter,
      server_ids: editForm.value.server_ids
    }
    await updateUser(editForm.value.id, payload)
    ElMessage.success(t('common.success'))
    editVisible.value = false
    fetchUsers()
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
    await deleteUser(deleteTarget.value.id)
    ElMessage.success(t('common.success'))
    deleteVisible.value = false
    fetchUsers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    deleting.value = false
  }
}

function approveUser(row) {
  approveTarget.value = row
  approveForm.value = { port_ssh: 20000, port_jupyter: 30000, server_ids: [] }
  approveVisible.value = true
}

async function doApprove() {
  approving.value = true
  try {
    await apiApprove(approveTarget.value.id, approveForm.value)
    ElMessage.success(t('common.success'))
    approveVisible.value = false
    fetchPendingUsers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    approving.value = false
  }
}

function rejectUser(row) {
  rejectTarget.value = row
  rejectForm.value = { reason: '' }
  rejectVisible.value = true
}

async function doReject() {
  rejecting.value = true
  try {
    await apiReject(rejectTarget.value.id, rejectForm.value)
    ElMessage.success(t('common.success'))
    rejectVisible.value = false
    fetchPendingUsers()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    rejecting.value = false
  }
}

onMounted(() => {
  fetchUsers()
  fetchServers()
})
</script>

<style lang="scss" scoped>
.user-management {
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
.pagination-wrapper {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>
