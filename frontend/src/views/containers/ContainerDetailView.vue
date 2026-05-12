<template>
  <div v-if="containerStore.currentContainer">
    <el-page-header @back="$router.back()" :title="containerStore.currentContainer.display_name || containerStore.currentContainer.container_name" />
    <el-card style="margin-top: 16px">
      <el-descriptions :column="2" border>
        <el-descriptions-item :label="$t('common.name')">{{ containerStore.currentContainer.container_name }}</el-descriptions-item>
        <el-descriptions-item :label="$t('common.status')">
          <el-tag :type="STATUS_TAG_TYPE[containerStore.currentContainer.status]">{{ containerStore.currentContainer.status }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item :label="$t('container.mode')">{{ containerStore.currentContainer.mode }}</el-descriptions-item>
        <el-descriptions-item :label="$t('container.image')">{{ containerStore.currentContainer.image }}</el-descriptions-item>
        <el-descriptions-item :label="$t('common.cpu')">{{ containerStore.currentContainer.cpu_limit }}</el-descriptions-item>
        <el-descriptions-item :label="$t('common.memory')">{{ formatBytes(containerStore.currentContainer.memory_limit) }}</el-descriptions-item>
        <el-descriptions-item :label="$t('common.createdAt')">{{ formatDateTime(containerStore.currentContainer.created_at) }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useContainerStore } from '@/stores/container'
import { formatBytes, formatDateTime } from '@/utils/format'
import { STATUS_TAG_TYPE } from '@/utils/constants'

const route = useRoute()
const containerStore = useContainerStore()
const containerId = parseInt(route.params.id)

onMounted(() => {
  containerStore.fetchContainer(containerId)
})
</script>
