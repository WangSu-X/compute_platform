import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { TaskStatus } from '../types'

export const useDashboardStore = defineStore('dashboard', () => {
  const selectedStatus = ref<TaskStatus | undefined>()
  const submitDialogOpen = ref(false)
  return { selectedStatus, submitDialogOpen }
})
