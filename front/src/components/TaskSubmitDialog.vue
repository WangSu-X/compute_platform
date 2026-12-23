<script setup lang="ts">
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { TaskInput } from '../api/tasks'

const props = defineProps<{ submit: (input: TaskInput) => Promise<unknown> }>()
const emit = defineEmits<{ close: [] }>()
const loading = ref(false)
const form = reactive({ name: '', gpu_count: 1, duration_seconds: undefined as number | undefined })

async function submit() {
  loading.value = true
  try {
    await props.submit({ ...form, name: form.name.trim(), duration_seconds: form.duration_seconds ?? null })
    emit('close')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '提交失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <el-dialog :model-value="true" title="提交 GPU 任务" width="460px" @close="emit('close')">
    <el-form label-width="100px">
      <el-form-item label="任务名称"><el-input v-model="form.name" maxlength="128" /></el-form-item>
      <el-form-item label="GPU 数量"><el-input-number v-model="form.gpu_count" :min="1" :max="4" /></el-form-item>
      <el-form-item label="运行时长"><el-input-number v-model="form.duration_seconds" :min="1" :controls="false" placeholder="手动完成" /></el-form-item>
    </el-form>
    <template #footer><el-button @click="emit('close')">取消</el-button><el-button type="primary" :loading="loading" :disabled="!form.name.trim()" @click="submit">提交任务</el-button></template>
  </el-dialog>
</template>
