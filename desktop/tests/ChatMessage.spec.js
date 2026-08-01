import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ChatMessage from '../src/components/ChatMessage.vue'


const createMessage = (role, content = 'message') => ({
  id: `${role}-1`,
  role,
  content,
  timestamp: new Date('2026-07-31T10:00:00.000Z'),
})

describe('ChatMessage', () => {
  it.each([
    ['user', 'chat-message--user'],
    ['assistant', 'chat-message--assistant'],
  ])('maps %s to its presentation class', (role, expectedClass) => {
    const wrapper = mount(ChatMessage, {
      props: { message: createMessage(role) },
    })

    expect(wrapper.classes()).toContain(expectedClass)
    expect(wrapper.attributes('data-message-role')).toBe(role)
  })

  it('renders complete multiline and long content', () => {
    const content = `first line\n${'https://example.com/long/'.repeat(10)}`
    const wrapper = mount(ChatMessage, {
      props: { message: createMessage('assistant', content) },
    })

    expect(wrapper.text()).toContain('first line')
    expect(wrapper.text()).toContain('https://example.com/long/')
  })
})
