<template>
  <div class="image-template">
    <div class="page-header">
      <h2>{{ $t('nav.images') }}</h2>
      <div>
        <el-button @click="handleSync" :loading="syncing">{{ $t('admin.syncImages') }}</el-button>
        <el-button type="primary" @click="openAdd">{{ $t('admin.addTemplate') }}</el-button>
      </div>
    </div>

    <el-table :data="templates" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="name" :label="$t('admin.templateName')" />
      <el-table-column prop="description" :label="$t('admin.description')" show-overflow-tooltip />
      <el-table-column prop="lxd_alias" :label="$t('admin.lxdAlias')" />
      <el-table-column :label="$t('admin.availableServers')" width="180">
        <template #default="{ row }">
          <span v-if="!row.server_ids?.length">{{ $t('admin.allServers') }}</span>
          <span v-else>{{ row.server_ids.join(', ') }}</span>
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

    <el-dialog v-model="dialogVisible" :title="isEdit ? $t('admin.editTemplate') : $t('admin.addTemplate')" width="500px">
      <el-form :model="form" label-width="120px">
        <el-form-item :label="$t('admin.templateName')">
          <el-input v-model="form.name" placeholder="ubuntu-22.04" />
        </el-form-item>
        <el-form-item :label="$t('admin.lxdAlias')">
          <el-input v-model="form.lxd_alias" placeholder="ubuntu:22.04" />
        </el-form-item>
        <el-form-item :label="$t('admin.description')">
          <el-input v-model="form.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item :label="$t('admin.availableServers')">
          <el-select v-model="form.server_ids" multiple style="width: 100%" :placeholder="$t('admin.assignServersPlaceholder')">
            <el-option v-for="s in servers" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
          <div class="form-hint">{{ $t('admin.assignServersHint') }}</div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="saveTemplate" :loading="saving">
          {{ $t('common.confirm') }}
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="deleteVisible" :title="$t('common.confirmDelete')" width="400px">
      <p>{{ $t('admin.deleteTemplateConfirm') }}</p>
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
import { getImageTemplates, createImageTemplate, updateImageTemplate, deleteImageTemplate, getServers, syncImages } from '@/api/admin'
import { sortServers } from '@/utils/sort'

const { t } = useI18n()

const loading = ref(false)
const templates = ref([])
const servers = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const form = ref({})
const saving = ref(false)
const deleteVisible = ref(false)
const deleteTarget = ref(null)
const deleting = ref(false)
const syncing = ref(false)

async function fetchTemplates() {
  loading.value = true
  try {
    const res = await getImageTemplates()
    templates.value = res.data.items || res.data
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    loading.value = false
  }
}

async function fetchServers() {
  try {
    const res = await getServers()
    servers.value = sortServers(res.data.items || res.data)
  } catch {}
}

function openAdd() {
  isEdit.value = false
  form.value = { name: '', lxd_alias: '', description: '', server_ids: [] }
  dialogVisible.value = true
}

function openEdit(row) {
  isEdit.value = true
  form.value = { ...row, server_ids: row.server_ids || [] }
  dialogVisible.value = true
}

async function saveTemplate() {
  saving.value = true
  try {
    const payload = { name: form.value.name, lxd_alias: form.value.lxd_alias, description: form.value.description, server_ids: form.value.server_ids }
    if (isEdit.value) {
      await updateImageTemplate(form.value.id, payload)
    } else {
      await createImageTemplate(payload)
    }
    ElMessage.success(t('common.success'))
    dialogVisible.value = false
    fetchTemplates()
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
    await deleteImageTemplate(deleteTarget.value.id)
    ElMessage.success(t('common.success'))
    deleteVisible.value = false
    fetchTemplates()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    deleting.value = false
  }
}

async function handleSync() {
  syncing.value = true
  try {
    const res = await syncImages()
    ElMessage.success(t('admin.syncImagesSuccess', res.data))
    fetchTemplates()
  } catch (e) {
    ElMessage.error(t('common.error'))
  } finally {
    syncing.value = false
  }
}

onMounted(() => {
  fetchTemplates()
  fetchServers()
})
</script>

<style lang="scss" scoped>
.image-template {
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
.form-hint {
  font-size: 12px;
  color: var(--q-text-muted);
  margin-top: 4px;
}
</style>
