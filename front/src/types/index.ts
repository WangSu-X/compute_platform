export type TaskStatus = 'QUEUED' | 'RUNNING' | 'COMPLETED' | 'CANCELED'

export interface Task {
  id: number
  name: string
  gpu_count: number
  duration_seconds: number | null
  status: TaskStatus
  node_id: number | null
  node_name: string | null
  gpu_indices: number[] | null
  created_at: string
  started_at: string | null
  finished_at: string | null
}

export interface TaskPage {
  items: Task[]
  total: number
  page: number
  page_size: number
}

export interface NodeGpu {
  index: number
  task_id: number | null
  task_name: string | null
}

export interface ClusterNode {
  id: number
  name: string
  gpu_count: number
  used_gpu_count: number
  free_gpu_count: number
  gpus: NodeGpu[]
}

export interface ClusterSummary {
  total_gpu_count: number
  used_gpu_count: number
  free_gpu_count: number
  task_counts: Record<TaskStatus, number>
}
