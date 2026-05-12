<template>
  <div v-if="server">
    <el-page-header @back="$router.back()" :title="server.name" />
    <el-card style="margin-top: 16px">
      <el-descriptions :column="2" border>
        <el-descriptions-item :label="$t('server.host')">{{ server.host }}</el-descriptions-item>
        <el-descriptions-item :label="$t('server.agentPort')">{{ server.agent_port }}</el-descriptions-item>
        <el-descriptions-item :label="$t('common.status')">
          <el-tag :type="statusTagType">{{ server.status }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item :label="$t('server.lastHeartbeat')">{{ formatDateTime(server.last_heartbeat) }}</el-descriptions-item>
      </el-descriptions>
      <h3 style="margin-top: 16px">{{ $t('server.realtime') }}</h3>
      <el-row :gutter="16">
        <el-col :span="8">
          <el-card>
            <div class="res-label">{{ $t('server.cpuUsage') }}</div>
            <div class="res-value">{{ realtime?.cpu_usage_percent?.toFixed(1) || 0 }}%</div>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card>
            <div class="res-label">{{ $t('common.memory') }}</div>
            <div class="res-value">{{ formatBytes(realtime?.memory_used_bytes) }} / {{ formatBytes(server.memory_total) }}</div>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card>
            <div class="res-label">{{ $t('server.loadAverage') }}</div>
            <div class="res-value">{{ realtime?.load_average?.toFixed(2) || 0 }}</div>
          </el-card>
        </el-col>
      </el-row>

      <h3 style="margin-top: 16px">{{ $t('server.resourceHistory') }}</h3>
      <el-card>
        <v-chart :option="serverChartOption" style="height: 320px" autoresize />
      </el-card>

      <template v-if="containerHistoryData.length">
        <h3 style="margin-top: 16px">{{ $t('server.runningContainers') }} - {{ $t('server.resourceHistory') }}</h3>
        <el-row :gutter="16">
          <el-col :span="12" v-for="(cd, name) in containerChartData" :key="name">
            <el-card style="margin-bottom: 16px">
              <template #header>
                <span class="chart-title">{{ name }}</span>
              </template>
              <v-chart :option="cd" style="height: 240px" autoresize />
            </el-card>
          </el-col>
        </el-row>
      </template>

      <h3 style="margin-top: 16px">{{ $t('server.runningContainers') }}</h3>
      <el-table :data="runningContainers" border size="small">
        <el-table-column prop="username" :label="$t('auth.username')" />
        <el-table-column prop="status" :label="$t('common.status')">
          <template #default="{ row }">
            <el-tag :type="STATUS_TAG_TYPE[row.status]">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="mode" :label="$t('container.mode')" />
        <el-table-column :label="$t('common.cpu')">
          <template #default="{ row }">{{ Math.round(row.cpu_limit) }} {{ $t('common.core') }}</template>
        </el-table-column>
        <el-table-column :label="$t('common.memory')">
          <template #default="{ row }">{{ bytesToGB1(row.memory_limit) }} GB</template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { useServerStore } from '@/stores/server'
import { usePolling } from '@/composables/usePolling'
import { formatBytes, bytesToGB1, formatDateTime } from '@/utils/format'
import { STATUS_TAG_TYPE } from '@/utils/constants'
import serverApi from '@/api/server'

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent, LegendComponent])

const route = useRoute()
const serverStore = useServerStore()
const serverId = parseInt(route.params.id)

const server = computed(() => serverStore.serverById(serverId))
const statusTagType = computed(() => STATUS_TAG_TYPE[server.value?.status] || '')
const realtime = computed(() => serverStore.getServerResources(serverId)?.realtime)
const runningContainers = computed(() => {
  const res = serverStore.getServerResources(serverId)
  return res?.containers || []
})

const historyData = ref([])
const containerHistoryData = ref([])

function formatTime(ts) {
  const d = new Date(ts)
  return `${d.getHours().toString().padStart(2, '0')}:${d.getMinutes().toString().padStart(2, '0')}`
}

const serverChartOption = computed(() => {
  const times = historyData.value.map(h => formatTime(h.timestamp))
  return {
    tooltip: { trigger: 'axis' },
    legend: { data: ['CPU %', 'Memory GB'], bottom: 0 },
    grid: { left: 60, right: 60, top: 30, bottom: 50 },
    xAxis: { type: 'category', data: times, axisLabel: { rotate: 30 } },
    yAxis: [
      { type: 'value', name: 'CPU %', max: 100, position: 'left' },
      { type: 'value', name: 'Memory GB', position: 'right' }
    ],
    series: [
      {
        name: 'CPU %',
        type: 'line',
        data: historyData.value.map(h => h.cpu_usage_percent?.toFixed(1)),
        smooth: true,
        itemStyle: { color: '#409eff' },
        areaStyle: { color: '#409eff22' }
      },
      {
        name: 'Memory GB',
        type: 'line',
        yAxisIndex: 1,
        data: historyData.value.map(h => h.memory_used_bytes ? (h.memory_used_bytes / (1024 ** 3)).toFixed(2) : null),
        smooth: true,
        itemStyle: { color: '#67c23a' },
        areaStyle: { color: '#67c23a22' }
      }
    ]
  }
})

const containerChartData = computed(() => {
  const runningNames = new Set(
    (runningContainers.value || [])
      .filter(c => c.status === 'running')
      .map(c => c.container_name)
  )
  const map = {}
  for (const entry of containerHistoryData.value) {
    for (const c of entry.containers || []) {
      if (!c.name || c.name.toLowerCase().includes('moss')) continue
      if (!runningNames.has(c.name)) continue
      if (!map[c.name]) {
        map[c.name] = { times: [], cpu: [], memory: [] }
      }
      map[c.name].times.push(formatTime(entry.timestamp))
      map[c.name].cpu.push(c.cpu_actual_usage_percent?.toFixed(1) ?? null)
      map[c.name].memory.push(c.memory_actual_usage_bytes ? (c.memory_actual_usage_bytes / (1024 ** 3)).toFixed(2) : null)
    }
  }
  const result = {}
  for (const [name, data] of Object.entries(map)) {
    result[name] = {
      tooltip: { trigger: 'axis' },
      legend: { data: ['CPU %', 'Memory GB'], bottom: 0 },
      grid: { left: 50, right: 50, top: 40, bottom: 45 },
      xAxis: { type: 'category', data: data.times, axisLabel: { rotate: 30, fontSize: 10 } },
      yAxis: [
        { type: 'value', name: 'CPU %', max: 100, position: 'left' },
        { type: 'value', name: 'Memory GB', position: 'right' }
      ],
      series: [
        {
          name: 'CPU %',
          type: 'line',
          data: data.cpu,
          smooth: true,
          itemStyle: { color: '#409eff' },
          areaStyle: { color: '#409eff22' }
        },
        {
          name: 'Memory GB',
          type: 'line',
          yAxisIndex: 1,
          data: data.memory,
          smooth: true,
          itemStyle: { color: '#67c23a' },
          areaStyle: { color: '#67c23a22' }
        }
      ]
    }
  }
  return result
})

async function fetchData() {
  await serverStore.fetchServerResources(serverId).catch(() => {})
  try {
    const [histRes, cHistRes] = await Promise.all([
      serverApi.history(serverId, 60),
      serverApi.containerHistory(serverId, 60)
    ])
    historyData.value = histRes.data || []
    containerHistoryData.value = cHistRes.data || []
  } catch {}
}

usePolling(fetchData, 5000)

onMounted(fetchData)
</script>

<style scoped>
.res-label { color: var(--q-text-secondary); font-size: 13px; }
.res-value { font-size: 24px; font-weight: bold; color: var(--q-text-primary); }
.chart-title { font-weight: 600; color: var(--q-text-primary); }
</style>
