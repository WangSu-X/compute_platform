import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import StatusTag from './StatusTag.vue'

describe('StatusTag', () => {
  it('shows a readable label for every task state', () => {
    const labels = {
      QUEUED: '排队中',
      RUNNING: '运行中',
      COMPLETED: '已完成',
      CANCELED: '已取消',
    } as const

    for (const [status, label] of Object.entries(labels)) {
      const wrapper = mount(StatusTag, {
        props: { status: status as keyof typeof labels },
        global: { stubs: { ElTag: { template: '<span><slot /></span>' } } },
      })
      expect(wrapper.text()).toBe(label)
    }
  })
})
// @vitest-environment jsdom

