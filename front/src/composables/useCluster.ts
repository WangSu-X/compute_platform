import { useQuery } from '@tanstack/vue-query'
import { getSummary, listNodes } from '../api/nodes'

export function useCluster() {
  const nodes = useQuery({ queryKey: ['nodes'], queryFn: listNodes, refetchInterval: 3000 })
  const summary = useQuery({ queryKey: ['summary'], queryFn: getSummary, refetchInterval: 3000 })
  return { nodes, summary }
}
