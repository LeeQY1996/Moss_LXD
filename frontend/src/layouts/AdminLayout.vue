<template>
  <el-container class="layout-container">
    <el-aside :width="sidebarCollapsed ? '64px' : '220px'" class="layout-aside">
      <div class="logo" @click="$router.push('/')">
        <span v-if="!sidebarCollapsed" class="logo-text">{{ $t('app.name') }}</span>
        <span v-else class="logo-text-short">Q</span>
      </div>
      <el-menu
        :default-active="$route.path"
        :collapse="sidebarCollapsed"
        router
        class="aside-menu"
        background-color="#ffffff"
        text-color="#606266"
        active-text-color="#409eff"
      >
        <el-menu-item index="/admin/users">
          <el-icon><User /></el-icon>
          <template #title>{{ $t('nav.users') }}</template>
        </el-menu-item>
        <el-menu-item index="/admin/servers">
          <el-icon><Monitor /></el-icon>
          <template #title>{{ $t('nav.serverMgmt') }}</template>
        </el-menu-item>
        <el-menu-item index="/admin/containers">
          <el-icon><Box /></el-icon>
          <template #title>{{ $t('nav.containerMgmt') }}</template>
        </el-menu-item>
        <el-menu-item index="/admin/images">
          <el-icon><Picture /></el-icon>
          <template #title>{{ $t('nav.images') }}</template>
        </el-menu-item>
        <el-menu-item index="/admin/config">
          <el-icon><Document /></el-icon>
          <template #title>{{ $t('nav.config') }}</template>
        </el-menu-item>
        <el-menu-item index="/admin/logs">
          <el-icon><Reading /></el-icon>
          <template #title>{{ $t('nav.logs') }}</template>
        </el-menu-item>
        <el-menu-item index="/admin/guide">
          <el-icon><Setting /></el-icon>
          <template #title>{{ $t('nav.adminGuide') }}</template>
        </el-menu-item>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="layout-header">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="toggleSidebar">
            <Fold v-if="!sidebarCollapsed" />
            <Expand v-else />
          </el-icon>
        </div>
        <div class="header-right">
          <LangSwitch />
          <RealtimeBadge />
          <el-dropdown @command="handleCommand">
            <span class="user-dropdown">
              {{ userStore.userInfo?.username }}
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="dashboard">{{ $t('nav.dashboard') }}</el-dropdown-item>
                <el-dropdown-item command="account">{{ $t('nav.account') }}</el-dropdown-item>
                <el-dropdown-item command="guide">{{ $t('nav.userGuide') }}</el-dropdown-item>
                <el-dropdown-item divided command="logout">{{ $t('nav.logout') }}</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main class="layout-main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { useWebsocketStore } from '@/stores/websocket'
import { useSettingsStore } from '@/stores/settings'
import LangSwitch from '@/components/common/LangSwitch.vue'
import RealtimeBadge from '@/components/common/RealtimeBadge.vue'

const router = useRouter()
const userStore = useUserStore()
const wsStore = useWebsocketStore()
const settingsStore = useSettingsStore()

const sidebarCollapsed = computed(() => settingsStore.sidebarCollapsed)

function toggleSidebar() {
  settingsStore.toggleSidebar()
}

function handleCommand(cmd) {
  if (cmd === 'logout') {
    userStore.logout()
    wsStore.disconnect()
    router.push('/login')
  } else if (cmd === 'dashboard') {
    router.push('/')
  } else if (cmd === 'account') {
    router.push('/account')
  } else if (cmd === 'guide') {
    router.push('/guide')
  }
}
</script>

<style lang="scss" scoped>
.layout-container {
  height: 100vh;
}
.layout-aside {
  background: var(--q-bg-card);
  border-right: 1px solid var(--q-border);
  transition: width 0.3s;
  overflow: hidden;
}
.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  border-bottom: 1px solid var(--q-border);
  &:hover {
    background: var(--el-fill-color-light);
  }
}
.logo-text {
  font-family: 'Orbitron', sans-serif;
  font-size: 16px;
  color: var(--q-accent);
  white-space: nowrap;
}
.logo-text-short {
  font-family: 'Orbitron', sans-serif;
  font-size: 20px;
  color: var(--q-accent);
}
.aside-menu {
  border-right: none;
}
.layout-header {
  background: var(--q-bg-card);
  border-bottom: 1px solid var(--q-border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
}
.header-left {
  display: flex;
  align-items: center;
}
.collapse-btn {
  font-size: 20px;
  cursor: pointer;
  color: var(--q-text-muted);
  &:hover {
    color: var(--q-accent);
  }
}
.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.user-dropdown {
  color: var(--q-text-primary);
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
}
.layout-main {
  background: var(--q-bg-primary);
}
</style>
