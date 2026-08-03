import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ChatHistory from '../src/components/ChatHistory.vue'
import ChatMessage from '../src/components/ChatMessage.vue'


const message = (id, role, content) => ({
  id,
  role,
  content,
  timestamp: new Date('2026-07-31T10:00:00.000Z'),
})

describe('ChatHistory', () => {
  it('shows an empty state without creating messages', () => {
    const wrapper = mount(ChatHistory, { props: { messages: [] } })

    expect(wrapper.get('[data-testid="chat-history-empty"]').isVisible()).toBe(true)
    expect(wrapper.findAllComponents(ChatMessage)).toHaveLength(0)
  })

  it('renders messages in their input order', () => {
    const wrapper = mount(ChatHistory, {
      props: {
        messages: [
          message('1', 'user', 'first'),
          message('2', 'assistant', 'second'),
        ],
      },
    })

    expect(wrapper.findAllComponents(ChatMessage).map(
      (item) => item.props('message').content,
    )).toEqual(['first', 'second'])
  })

  it('scrolls its viewport to the latest message', async () => {
    const wrapper = mount(ChatHistory, {
      props: { messages: [message('1', 'user', 'first')] },
    })
    const viewport = wrapper.get('[data-testid="chat-history"]')
    Object.defineProperty(viewport.element, 'scrollHeight', {
      configurable: true,
      value: 420,
    })

    await wrapper.setProps({
      messages: [
        message('1', 'user', 'first'),
        message('2', 'assistant', 'second'),
      ],
    })
    await wrapper.vm.$nextTick()

    expect(viewport.element.scrollTop).toBe(420)
  })

  it('scrolls to the latest message when mounted with existing history', async () => {
    const wrapper = mount(ChatHistory, {
      props: {
        messages: [
          message('1', 'user', 'first'),
          message('2', 'assistant', 'second'),
        ],
      },
    })
    const viewport = wrapper.get('[data-testid="chat-history"]')
    Object.defineProperty(viewport.element, 'scrollHeight', {
      configurable: true,
      value: 360,
    })

    await wrapper.vm.$nextTick()

    expect(viewport.element.scrollTop).toBe(360)
  })
})
