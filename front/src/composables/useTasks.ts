import { computed, type Ref } from 'vue'
import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { cancelTask, completeTask, createTask, listTasks } from '../api/tasks'
import type { TaskStatus } from '../types'

export function useTasks(status: Ref<TaskStatus | undefined>) {
  const client = useQueryClient()
  const refresh = () => Promise.all([
    client.invalidateQueries({ queryKey: ['tasks'] }),
    client.invalidateQueries({ queryKey: ['nodes'] }),
    client.invalidateQueries({ queryKey: ['summary'] }),
  ])
  const tasks = useQuery({
    queryKey: computed(() => ['tasks', status.value]),
    queryFn: () => listTasks(status.value),
    refetchInterval: 3000,
  })
  return {
    tasks,
    create: useMutation({ mutationFn: createTask, onSuccess: refresh }),
    complete: useMutation({ mutationFn: completeTask, onSuccess: refresh }),
    cancel: useMutation({ mutationFn: cancelTask, onSuccess: refresh }),
  }
}
