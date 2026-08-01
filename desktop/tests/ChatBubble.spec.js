import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ChatBubble from '../src/components/ChatBubble.vue'


describe('ChatBubble', () => {
  it('is hidden when message is empty', () => {
    const wrapper = mount(ChatBubble)

    expect(wrapper.get('[data-testid="chat-bubble"]').isVisible()).toBe(false)
  })

  it('shows a non-empty message', () => {
    const wrapper = mount(ChatBubble, {
      props: {
        message: '你好，我是 Companion',
      },
    })

    const bubble = wrapper.get('[data-testid="chat-bubble"]')
    expect(bubble.isVisible()).toBe(true)
    expect(bubble.text()).toBe('你好，我是 Companion')
  })

  it('renders long text without truncating its content', () => {
    const message = `这是一段很长的中文回复 ${'https://example.com/very-long-path/'.repeat(8)}`
    const wrapper = mount(ChatBubble, {
      props: { message },
    })

    expect(wrapper.get('[data-testid="chat-bubble"]').text()).toBe(message)
  })

  it('emits close from the no-drag close button', async () => {
    const wrapper = mount(ChatBubble, {
      props: { message: 'Keep this readable' },
    })

    const close = wrapper.get('[data-testid="close-chat-bubble"]')
    expect(close.classes()).toContain('chat-bubble__close--interactive')
    await close.trigger('click')

    expect(wrapper.emitted('close')).toEqual([[]])
  })

  it('reserves an instant message source without changing rendering', () => {
    const wrapper = mount(ChatBubble, {
      props: { message: 'Complete reply' },
    })

    expect(wrapper.props('messageSource')).toBe('instant')
    expect(wrapper.attributes('data-message-source')).toBe('instant')
    expect(wrapper.text()).toContain('Complete reply')
  })
})
