<script setup lang="ts">
import { computed } from 'vue'
import { ElMessage } from 'element-plus'
import { useTasks } from '../composables/useTasks'
import { useCluster } from '../composables/useCluster'
import type { TaskStatus } from '../types'
import { useDashboardStore } from '../stores/dashboard'
import TaskSubmitDialog from '../components/TaskSubmitDialog.vue'
import TaskTable from '../components/TaskTable.vue'

const dashboard = useDashboardStore()
const status = computed({
  get: () => dashboard.selectedStatus,
  set: (value: TaskStatus | undefined) => { dashboard.selectedStatus = value },
})
const dialogOpen = computed({
  get: () => dashboard.submitDialogOpen,
  set: (value: boolean) => { dashboard.submitDialogOpen = value },
})
const { tasks, create, complete, cancel } = useTasks(status)
const { nodes, summary } = useCluster()
const pendingId = computed(() => complete.isPending.value ? complete.variables.value : cancel.variables.value)
const statusSelection = computed({
  get: () => status.value ?? '',
  set: (value: string) => { status.value = (value || undefined) as TaskStatus | undefined },
})
const statuses: { label: string; value: TaskStatus | undefined }[] = [
  { label: '全部', value: undefined }, { label: '排队中', value: 'QUEUED' },
  { label: '运行中', value: 'RUNNING' }, { label: '已完成', value: 'COMPLETED' },
  { label: '已取消', value: 'CANCELED' },
]

function reportError(error: unknown) {
  ElMessage.error(error instanceof Error ? error.message : '操作失败')
}
</script>

<template>
  <main class="dashboard">
    <header class="page-heading"><div><p class="eyebrow">COMPUTE PLATFORM</p><h1>GPU 任务管理</h1></div><el-button type="primary" size="large" @click="dialogOpen = true">＋ 提交任务</el-button></header>
    <el-alert v-if="summary.isError.value || nodes.isError.value || tasks.isError.value" type="error" show-icon :closable="false" title="无法连接后端服务，请检查服务状态。" />
    <section class="summary-grid">
      <article class="summary-card"><span>GPU 总量</span><strong>{{ summary.data.value?.total_gpu_count ?? '—' }}</strong><small>集群计算资源</small></article>
      <article class="summary-card"><span>GPU 已用</span><strong class="accent">{{ summary.data.value?.used_gpu_count ?? '—' }}</strong><small>正在运行任务使用</small></article>
      <article class="summary-card"><span>GPU 空闲</span><strong>{{ summary.data.value?.free_gpu_count ?? '—' }}</strong><small>当前可调度资源</small></article>
      <article class="summary-card"><span>运行中任务</span><strong>{{ summary.data.value?.task_counts.RUNNING ?? '—' }}</strong><small>等待 {{ summary.data.value?.task_counts.QUEUED ?? 0 }} 项</small></article>
    </section>
    <section class="section-block"><div class="section-heading"><div><p class="eyebrow">HARDWARE</p><h2>节点资源</h2></div><span class="muted">{{ nodes.data.value?.length ?? 0 }} 个计算节点</span></div>
      <div class="node-grid"><article v-for="node in nodes.data.value" :key="node.id" class="node-card"><div class="node-heading"><div><h3>{{ node.name }}</h3><span class="muted">GPU 节点</span></div><strong>{{ node.used_gpu_count }} <span>/ {{ node.gpu_count }}</span></strong></div><div class="gpu-list"><el-tooltip v-for="gpu in node.gpus" :key="gpu.index" :content="gpu.task_name ? `${gpu.task_name} · GPU ${gpu.index}` : `GPU ${gpu.index} · 空闲`"><div class="gpu-slot" :class="{ occupied: gpu.task_id !== null }"><span>GPU</span><strong>{{ String(gpu.index).padStart(2, '0') }}</strong><i /></div></el-tooltip></div><div class="node-footer"><span><i class="dot idle" />空闲 {{ node.free_gpu_count }}</span><span><i class="dot busy" />使用 {{ node.used_gpu_count }}</span></div></article></div>
    </section>
    <section class="section-block task-section"><div class="section-heading"><div><p class="eyebrow">WORKLOADS</p><h2>任务队列</h2></div><el-segmented v-model="statusSelection" :options="statuses.map(item => ({ label: item.label, value: item.value ?? '' }))" /></div><div class="table-card"><TaskTable :tasks="tasks.data.value?.items ?? []" :pending-id="pendingId" @complete="id => complete.mutate(id, { onError: reportError })" @cancel="id => cancel.mutate(id, { onError: reportError })" /></div></section>
    <TaskSubmitDialog v-if="dialogOpen" :submit="input => create.mutateAsync(input)" @close="dialogOpen = false" />
  </main>
</template>
