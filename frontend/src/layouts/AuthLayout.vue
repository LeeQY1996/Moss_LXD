<template>
  <div class="auth-layout">
    <div class="auth-card">
      <router-view />
    </div>
  </div>
</template>

<style lang="scss" scoped>
.auth-layout {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--q-bg-primary);
  padding: 40px 20px;
}
.auth-card {
  width: 100%;
  max-width: 420px;
  padding: 48px 40px;
  background: var(--q-bg-card);
  border-radius: 16px;
  border: 1px solid var(--q-border);
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.06);
}
</style>
