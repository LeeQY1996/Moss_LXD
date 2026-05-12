<template>
  <div class="resource-form">
    <el-form-item :label="$t('container.cpu')">
      <el-input-number :model-value="modelValue.cpu" @update:model-value="update('cpu', $event)"
        :min="1" :max="64" />
    </el-form-item>
    <el-form-item :label="$t('container.memory')">
      <el-input :model-value="modelValue.memory" @update:model-value="update('memory', $event)"
        placeholder="2GB" />
    </el-form-item>
    <el-form-item :label="$t('container.disk')">
      <el-input :model-value="modelValue.disk" @update:model-value="update('disk', $event)"
        placeholder="20GB" />
    </el-form-item>
  </div>
</template>

<script setup>
const props = defineProps({
  modelValue: { type: Object, required: true }
})

const emit = defineEmits(['update:modelValue'])

function update(key, val) {
  emit('update:modelValue', { ...props.modelValue, [key]: val })
}
</script>

<style lang="scss" scoped>
.resource-form {
  width: 100%;
}
</style>
