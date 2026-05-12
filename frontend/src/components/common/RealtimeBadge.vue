<template>
  <el-tag :type="wsStore.connected ? 'success' : 'info'" size="small">
    {{ wsStore.connected ? $t('common.wsConnected') : $t('common.wsDisconnected') }}
  </el-tag>
</template>

<script setup>
import { useWebsocketStore } from '@/stores/websocket'
const wsStore = useWebsocketStore()
</script>
