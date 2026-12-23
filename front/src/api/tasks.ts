import { http } from './http'
import type { Task, TaskPage, TaskStatus } from '../types'

export interface TaskInput {
  name: string
  gpu_count: number
  duration_seconds: number | null
}

export async function listTasks(status?: TaskStatus): Promise<TaskPage> {
  return (await http.get<TaskPage>('/tasks', { params: { status } })).data
}

export async function createTask(input: TaskInput): Promise<Task> {
  return (await http.post<Task>('/tasks', input)).data
}

export async function completeTask(id: number): Promise<Task> {
  return (await http.post<Task>(`/tasks/${id}/complete`)).data
}

export async function cancelTask(id: number): Promise<Task> {
  return (await http.post<Task>(`/tasks/${id}/cancel`)).data
}
