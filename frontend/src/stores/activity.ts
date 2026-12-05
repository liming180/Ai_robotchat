import { defineStore } from 'pinia'
import { ref } from 'vue'
import { aiFetch, javaFetch } from '@/lib/api'

export interface ActivityItem {
  kind: '记忆' | '情绪' | '随笔'
  text: string
  createdAt: string
}

interface ActivityResponse { items?: ActivityItem[] }

export const useActivityStore = defineStore('activity', () => {
  const items = ref<ActivityItem[]>([])
  const loading = ref(false)
  const error = ref('')

  async function loadActivities(days = 7, limit = 10): Promise<void> {
    loading.value = true
    error.value = ''
    const query = `days=${days}&limit=${limit}`
    const [java, python] = await Promise.allSettled([
      javaFetch<ActivityResponse>(`/api/v1/users/me/activities?${query}`),
      aiFetch<ActivityResponse>(`/api/v1/activities?${query}`),
    ])
    const failed: string[] = []
    const merged: ActivityItem[] = []
    for (const [result, label] of [[java, '随笔'], [python, '记忆与情绪']] as const) {
      if (result.status === 'fulfilled') merged.push(...(result.value?.items ?? []))
      else failed.push(label)
    }
    items.value = merged
      .filter(item => item && item.text && item.createdAt && !Number.isNaN(Date.parse(item.createdAt)))
      .sort((a, b) => Date.parse(b.createdAt) - Date.parse(a.createdAt))
      .filter((item, index, list) => list.findIndex(other =>
        other.kind === item.kind && other.text === item.text && other.createdAt === item.createdAt,
      ) === index)
      .slice(0, limit)
    if (failed.length) error.value = `${failed.join('、')}动态暂时无法加载，已保留其他动态。`
    if (java.status === 'rejected' && python.status === 'rejected') {
      error.value = `动态加载失败：${(java.reason as Error).message || '请稍后重试'}`
    }
    loading.value = false
  }

  return { items, loading, error, loadActivities }
})
