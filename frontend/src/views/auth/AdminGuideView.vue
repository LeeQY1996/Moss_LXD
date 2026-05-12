<template>
  <div class="admin-guide">
    <div class="page-header">
      <h2>{{ $t('guide.admin.title') }}</h2>
    </div>

    <!-- User Management -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.admin.userMgmt.title') }}</span>
      </template>
      <div class="guide-content">
        <h4>{{ $t('guide.admin.userMgmt.approve.title') }}</h4>
        <ol>
          <li>{{ $t('guide.admin.userMgmt.approve.step1') }}</li>
          <li>{{ $t('guide.admin.userMgmt.approve.step2') }}</li>
          <li>{{ $t('guide.admin.userMgmt.approve.step3') }}</li>
        </ol>
        <p class="note">{{ $t('guide.admin.userMgmt.approve.note') }}</p>

        <h4>{{ $t('guide.admin.userMgmt.createUser.title') }}</h4>
        <ol>
          <li>{{ $t('guide.admin.userMgmt.createUser.step1') }}</li>
          <li>{{ $t('guide.admin.userMgmt.createUser.step2') }}</li>
          <li>{{ $t('guide.admin.userMgmt.createUser.step3') }}</li>
        </ol>
        <p class="note">{{ $t('guide.admin.userMgmt.createUser.note') }}</p>

        <h4>{{ $t('guide.admin.userMgmt.disable.title') }}</h4>
        <p>{{ $t('guide.admin.userMgmt.disable.desc') }}</p>

        <h4>{{ $t('guide.admin.userMgmt.unlock.title') }}</h4>
        <p>{{ $t('guide.admin.userMgmt.unlock.desc') }}</p>

        <h4>{{ $t('guide.admin.userMgmt.resetPwd.title') }}</h4>
        <ol>
          <li>{{ $t('guide.admin.userMgmt.resetPwd.step1') }}</li>
          <li>{{ $t('guide.admin.userMgmt.resetPwd.step2') }}</li>
        </ol>

        <h4>{{ $t('guide.admin.userMgmt.deleteUser.title') }}</h4>
        <p>{{ $t('guide.admin.userMgmt.deleteUser.desc') }}</p>
        <p class="warning">{{ $t('guide.admin.userMgmt.deleteUser.warning') }}</p>
      </div>
    </el-card>

    <!-- Server Management -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.admin.serverMgmt.title') }}</span>
      </template>
      <div class="guide-content">
        <ul>
          <li>{{ $t('guide.admin.serverMgmt.item1') }}</li>
          <li>{{ $t('guide.admin.serverMgmt.item2') }}</li>
          <li>{{ $t('guide.admin.serverMgmt.item3') }}</li>
        </ul>
        <p class="note">{{ $t('guide.admin.serverMgmt.reserveNote') }}</p>
      </div>
    </el-card>

    <!-- Container Management -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.admin.containerMgmt.title') }}</span>
      </template>
      <div class="guide-content">
        <ul>
          <li>{{ $t('guide.admin.containerMgmt.item1') }}</li>
          <li>{{ $t('guide.admin.containerMgmt.item2') }}</li>
          <li>{{ $t('guide.admin.containerMgmt.item3') }}</li>
        </ul>
      </div>
    </el-card>

    <!-- Image Template Management -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.admin.imageMgmt.title') }}</span>
      </template>
      <div class="guide-content">
        <p>{{ $t('guide.admin.imageMgmt.desc') }}</p>
        <ol>
          <li>{{ $t('guide.admin.imageMgmt.step1') }}</li>
          <li>{{ $t('guide.admin.imageMgmt.step2') }}</li>
        </ol>
      </div>
    </el-card>

    <!-- System Config -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.admin.config.title') }}</span>
      </template>
      <div class="guide-content">
        <p>{{ $t('guide.admin.config.desc') }}</p>
        <ul>
          <li>{{ $t('guide.admin.config.item1') }}</li>
          <li>{{ $t('guide.admin.config.item2') }}</li>
        </ul>
      </div>
    </el-card>

    <!-- Operation Logs -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.admin.logs.title') }}</span>
      </template>
      <div class="guide-content">
        <p>{{ $t('guide.admin.logs.desc') }}</p>
      </div>
    </el-card>

    <!-- Login Lockout -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.admin.lockout.title') }}</span>
      </template>
      <div class="guide-content">
        <ul>
          <li>{{ $t('guide.admin.lockout.userRule') }}</li>
          <li>{{ $t('guide.admin.lockout.adminRule') }}</li>
        </ul>
      </div>
    </el-card>

    <!-- Resource Allocation -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.admin.resource.title') }}</span>
      </template>
      <div class="guide-content">
        <ul>
          <li>{{ $t('guide.admin.resource.item1') }}</li>
          <li>{{ $t('guide.admin.resource.item2') }}</li>
          <li>{{ $t('guide.admin.resource.item3') }}</li>
        </ul>
        <p class="note">{{ $t('guide.admin.resource.note') }}</p>
      </div>
    </el-card>

    <!-- Port Allocation -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.admin.port.title') }}</span>
      </template>
      <div class="guide-content">
        <ul>
          <li>{{ $t('guide.admin.port.item1') }}</li>
          <li>{{ $t('guide.admin.port.item2') }}</li>
        </ul>
      </div>
    </el-card>
  </div>
</template>

<script setup>
</script>

<style lang="scss" scoped>
.admin-guide {
  padding: 20px;
  max-width: 900px;
}
.page-header {
  margin-bottom: 24px;
  h2 {
    color: var(--q-text-primary);
    margin: 0;
  }
}
.guide-card {
  margin-bottom: 16px;
  :deep(.el-card__header) {
    border-bottom: 1px solid var(--q-border);
    padding: 16px 20px;
  }
}
.card-title {
  color: var(--q-accent);
  font-weight: 600;
  font-size: 16px;
}
.guide-content {
  color: var(--q-text-primary);
  line-height: 1.8;
  h4 {
    color: var(--q-accent-blue);
    margin: 16px 0 8px;
    font-size: 15px;
  }
  p {
    color: var(--q-text-secondary);
    margin: 8px 0;
  }
  ol, ul {
    padding-left: 20px;
    color: var(--q-text-secondary);
    li {
      margin: 6px 0;
    }
  }
  .note {
    color: var(--q-accent);
    font-size: 13px;
    background: var(--q-accent-dim);
    padding: 8px 12px;
    border-radius: 6px;
    margin: 12px 0;
  }
  .warning {
    color: var(--q-danger);
    font-size: 13px;
    background: #f56c6c22;
    padding: 8px 12px;
    border-radius: 6px;
    margin: 12px 0;
  }
}
</style>
