import { http } from './http'
import type { ClusterNode, ClusterSummary } from '../types'

export async function listNodes(): Promise<ClusterNode[]> {
  return (await http.get<ClusterNode[]>('/nodes')).data
}

export async function getSummary(): Promise<ClusterSummary> {
  return (await http.get<ClusterSummary>('/cluster/summary')).data
}
