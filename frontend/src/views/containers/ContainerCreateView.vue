<template>
  <div>
    <h2>{{ $t('container.createContainer') }}</h2>
    <el-card style="max-width: 600px">
      <el-form :model="form" :rules="rules" ref="formRef" label-position="top">
        <el-form-item :label="$t('container.selectServer')" prop="server_id">
          <el-select v-model="form.server_id" style="width: 100%" @change="onServerChange">
            <el-option
              v-for="s in availableServers" :key="s.id" :label="s.name" :value="s.id"
              :disabled="s.status !== 'online' || serverHasContainers(s.id)"
            />
          </el-select>
        </el-form-item>
        <el-form-item :label="$t('container.selectImage')" prop="image_template_id">
          <el-select v-model="form.image_template_id" style="width: 100%">
            <el-option v-for="t in filteredTemplates" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
        </el-form-item>
        <el-form-item :label="$t('container.displayName')">
          <el-input v-model="form.display_name" />
        </el-form-item>
        <el-alert type="info" :closable="false" style="margin-bottom: 16px">
          {{ $t('container.resourceAllocatedOnStart') }}
        </el-alert>
        <el-form-item>
          <el-button type="primary" @click="handleCreate" :loading="loading">{{ $t('common.create') }}</el-button>
          <el-button @click="$router.back()">{{ $t('common.cancel') }}</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { reactive, ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useServerStore } from '@/stores/server'
import { useContainerStore } from '@/stores/container'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import serverApi from '@/api/server'

const route = useRoute()
const router = useRouter()
const { t } = useI18n()
const serverStore = useServerStore()
const containerStore = useContainerStore()
const userStore = useUserStore()
const templates = ref([])
const loading = ref(false)
const formRef = ref()

const form = reactive({
  server_id: route.query.server_id ? parseInt(route.query.server_id) : null,
  image_template_id: null,
  display_name: ''
})

const rules = {
  server_id: [{ required: true, message: () => t('container.serverRequired'), trigger: 'change' }],
  image_template_id: [{ required: true, message: () => t('container.imageRequired'), trigger: 'change' }]
}

const availableServers = computed(() =>
  userStore.isAdmin ? serverStore.servers : serverStore.servers.filter((s) => userStore.accessibleServerIds.includes(s.id))
)

const filteredTemplates = computed(() =>
  form.server_id ? templates.value.filter((t) => !t.server_ids?.length || t.server_ids.includes(form.server_id)) : []
)

function serverHasContainers(serverId) {
  return containerStore.containers.some((c) => c.server_id === serverId)
}

function onServerChange() {
  form.image_template_id = null
}

async function handleCreate() {
  try {
    await formRef.value.validate()
  } catch { return }
  loading.value = true
  try {
    await containerStore.create(form)
    ElMessage.success(t('container.creationRequested'))
    router.push('/containers')
  } catch {} finally {
    loading.value = false
  }
}

onMounted(async () => {
  await serverStore.fetchServers()
  await containerStore.fetchContainers()
  try {
    const res = await serverApi.imageTemplates()
    templates.value = res.data
  } catch {}
})
</script>
