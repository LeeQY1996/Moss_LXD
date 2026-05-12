<template>
  <div class="user-guide">
    <div class="page-header">
      <h2>{{ $t('guide.user.title') }}</h2>
    </div>

    <!-- Registration & Login -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.user.regLogin.title') }}</span>
      </template>
      <div class="guide-content">
        <ol>
          <li>{{ $t('guide.user.regLogin.step1') }}</li>
          <li>{{ $t('guide.user.regLogin.step2') }}</li>
          <li>{{ $t('guide.user.regLogin.step3') }}</li>
          <li>{{ $t('guide.user.regLogin.step4') }}</li>
          <li>{{ $t('guide.user.regLogin.step5') }}</li>
        </ol>
      </div>
    </el-card>

    <!-- Dashboard -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.user.dashboard.title') }}</span>
      </template>
      <div class="guide-content">
        <p>{{ $t('guide.user.dashboard.desc') }}</p>
        <ul>
          <li>{{ $t('guide.user.dashboard.item1') }}</li>
          <li>{{ $t('guide.user.dashboard.item2') }}</li>
          <li>{{ $t('guide.user.dashboard.item3') }}</li>
        </ul>
      </div>
    </el-card>

    <!-- Server List -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.user.server.title') }}</span>
      </template>
      <div class="guide-content">
        <p>{{ $t('guide.user.server.desc') }}</p>
        <ul>
          <li>{{ $t('guide.user.server.item1') }}</li>
          <li>{{ $t('guide.user.server.item2') }}</li>
          <li>{{ $t('guide.user.server.item3') }}</li>
        </ul>
      </div>
    </el-card>

    <!-- Container Management -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.user.container.title') }}</span>
      </template>
      <div class="guide-content">
        <h4>{{ $t('guide.user.container.create.title') }}</h4>
        <ol>
          <li>{{ $t('guide.user.container.create.step1') }}</li>
          <li>{{ $t('guide.user.container.create.step2') }}</li>
          <li>{{ $t('guide.user.container.create.step3') }}</li>
          <li>{{ $t('guide.user.container.create.step4') }}</li>
        </ol>
        <p class="note">{{ $t('guide.user.container.create.note') }}</p>

        <h4>{{ $t('guide.user.container.start.title') }}</h4>
        <ol>
          <li>{{ $t('guide.user.container.start.step1') }}</li>
          <li>{{ $t('guide.user.container.start.step2') }}</li>
          <li>{{ $t('guide.user.container.start.step3') }}</li>
        </ol>

        <h4>{{ $t('guide.user.container.compute.title') }}</h4>
        <p>{{ $t('guide.user.container.compute.desc') }}</p>
        <ul>
          <li>{{ $t('guide.user.container.compute.item1') }}</li>
          <li>{{ $t('guide.user.container.compute.item2') }}</li>
          <li>{{ $t('guide.user.container.compute.item3') }}</li>
        </ul>
        <p class="note">{{ $t('guide.user.container.compute.note') }}</p>

        <h4>{{ $t('guide.user.container.transfer.title') }}</h4>
        <p>{{ $t('guide.user.container.transfer.desc') }}</p>
        <ul>
          <li>{{ $t('guide.user.container.transfer.item1') }}</li>
          <li>{{ $t('guide.user.container.transfer.item2') }}</li>
        </ul>

        <h4>{{ $t('guide.user.container.stop.title') }}</h4>
        <p>{{ $t('guide.user.container.stop.desc') }}</p>
        <p class="note">{{ $t('guide.user.container.stop.note') }}</p>

        <h4>{{ $t('guide.user.container.switchMode.title') }}</h4>
        <p>{{ $t('guide.user.container.switchMode.desc') }}</p>
        <ul>
          <li><strong>{{ $t('guide.user.container.switchMode.compute') }}：</strong>{{ $t('guide.user.container.switchMode.computeDesc') }}</li>
          <li><strong>{{ $t('guide.user.container.switchMode.transfer') }}：</strong>{{ $t('guide.user.container.switchMode.transferDesc') }}</li>
        </ul>
        <p class="note">{{ $t('guide.user.container.switchMode.note') }}</p>

        <h4>{{ $t('guide.user.container.delete.title') }}</h4>
        <p>{{ $t('guide.user.container.delete.desc') }}</p>
        <p class="warning">{{ $t('guide.user.container.delete.warning') }}</p>

        <h4>{{ $t('guide.user.container.copy.title') }}</h4>
        <p>{{ $t('guide.user.container.copy.desc') }}</p>
        <ol>
          <li>{{ $t('guide.user.container.copy.step1') }}</li>
          <li>{{ $t('guide.user.container.copy.step2') }}</li>
          <li>{{ $t('guide.user.container.copy.step3') }}</li>
        </ol>
        <p class="note">{{ $t('guide.user.container.copy.note') }}</p>

        <h4>{{ $t('guide.user.container.migrate.title') }}</h4>
        <p>{{ $t('guide.user.container.migrate.desc') }}</p>
        <ol>
          <li>{{ $t('guide.user.container.migrate.step1') }}</li>
          <li>{{ $t('guide.user.container.migrate.step2') }}</li>
          <li>{{ $t('guide.user.container.migrate.step3') }}</li>
        </ol>
        <p class="warning">{{ $t('guide.user.container.migrate.warning') }}</p>
      </div>
    </el-card>

    <!-- Connect to Container -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.user.connect.title') }}</span>
      </template>
      <div class="guide-content">
        <p>{{ $t('guide.user.connect.desc') }}</p>
        <ul>
          <li>{{ $t('guide.user.connect.ssh') }}</li>
          <li>{{ $t('guide.user.connect.jupyter') }}</li>
        </ul>
        <p class="note">{{ $t('guide.user.connect.defaultPassword') }}</p>
        <p class="note">{{ $t('guide.user.connect.jupyterNote') }}</p>
      </div>
    </el-card>

    <!-- Account Security -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.user.security.title') }}</span>
      </template>
      <div class="guide-content">
        <ul>
          <li>{{ $t('guide.user.security.loginLock') }}</li>
          <li>{{ $t('guide.user.security.firstLogin') }}</li>
          <li>{{ $t('guide.user.security.changePassword') }}</li>
        </ul>
      </div>
    </el-card>

    <!-- Account Settings -->
    <el-card class="guide-card">
      <template #header>
        <span class="card-title">{{ $t('guide.user.account.title') }}</span>
      </template>
      <div class="guide-content">
        <ul>
          <li>{{ $t('guide.user.account.email') }}</li>
          <li>{{ $t('guide.user.account.password') }}</li>
        </ul>
      </div>
    </el-card>
  </div>
</template>

<script setup>
</script>

<style lang="scss" scoped>
.user-guide {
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
