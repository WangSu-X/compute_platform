<script setup lang="ts">
import type { Task } from '../types'
import StatusTag from './StatusTag.vue'

defineProps<{
  tasks: Task[]
  pendingId: number | undefined
}>()
const emit = defineEmits<{ complete: [id: number]; cancel: [id: number] }>()
</script>

<template>
  <el-table :data="tasks" row-key="id" stripe>
    <el-table-column prop="id" label="ID" width="75" />
    <el-table-column prop="name" label="任务名称" min-width="150" />
    <el-table-column prop="gpu_count" label="GPU" width="75" />
    <el-table-column label="状态" width="110"><template #default="scope"><StatusTag :status="scope.row.status" /></template></el-table-column>
    <el-table-column label="节点 / GPU" min-width="150"><template #default="scope">{{ scope.row.node_name || '—' }}<span v-if="scope.row.gpu_indices"> · {{ scope.row.gpu_indices.join(', ') }}</span></template></el-table-column>
    <el-table-column label="创建时间" min-width="170"><template #default="scope">{{ new Date(scope.row.created_at).toLocaleString() }}</template></el-table-column>
    <el-table-column label="操作" width="165" fixed="right">
      <template #default="scope">
        <template v-if="scope.row.status === 'RUNNING'">
          <el-popconfirm title="确认完成此任务？" @confirm="emit('complete', scope.row.id)"><template #reference><el-button link type="success" :loading="pendingId === scope.row.id">完成</el-button></template></el-popconfirm>
          <el-popconfirm title="确认取消此任务？" @confirm="emit('cancel', scope.row.id)"><template #reference><el-button link type="danger" :loading="pendingId === scope.row.id">取消</el-button></template></el-popconfirm>
        </template>
        <el-popconfirm v-else-if="scope.row.status === 'QUEUED'" title="确认取消此任务？" @confirm="emit('cancel', scope.row.id)"><template #reference><el-button link type="danger" :loading="pendingId === scope.row.id">取消</el-button></template></el-popconfirm>
      </template>
    </el-table-column>
    <template #empty><el-empty description="暂无任务" /></template>
  </el-table>
</template>
