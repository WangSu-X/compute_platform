<script setup lang="ts">
import type { TaskStatus } from '../types'

defineProps<{ status: TaskStatus }>()
const labels: Record<TaskStatus, string> = { QUEUED: '排队中', RUNNING: '运行中', COMPLETED: '已完成', CANCELED: '已取消' }
</script>

<template><el-tag :type="status === 'RUNNING' ? 'success' : status === 'QUEUED' ? 'warning' : 'info'">{{ labels[status] }}</el-tag></template>
