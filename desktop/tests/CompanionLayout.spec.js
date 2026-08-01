import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import CompanionLayout from '../src/components/CompanionLayout.vue'


const slots = {
  avatar: '<div data-testid="avatar-slot" />',
  history: '<div data-testid="history-slot" />',
  bubble: '<div data-testid="bubble-slot" />',
  input: '<div data-testid="input-slot" />',
}

describe('CompanionLayout', () => {
  it('keeps history hidden and avatar central in companion mode', () => {
    const wrapper = mount(CompanionLayout, {
      props: { mode: 'companion' },
      slots,
    })

    expect(wrapper.classes()).toContain('companion-layout--companion')
    expect(wrapper.find('[data-testid="avatar-slot"]').exists()).toBe(true)
    expect(wrapper.get('[data-testid="history-slot"]').isVisible()).toBe(false)
    expect(wrapper.find('[data-testid="bubble-slot"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="input-slot"]').exists()).toBe(true)
  })

  it('shows conversation history in chat mode', () => {
    const wrapper = mount(CompanionLayout, {
      props: { mode: 'chat' },
      slots,
    })

    expect(wrapper.classes()).toContain('companion-layout--chat')
    expect(wrapper.get('[data-testid="history-slot"]').isVisible()).toBe(true)
  })

  it('emits the opposite mode from its no-drag control', async () => {
    const wrapper = mount(CompanionLayout, {
      props: { mode: 'companion' },
      slots,
    })

    const control = wrapper.get('[data-testid="mode-toggle"]')
    expect(control.classes()).toContain('mode-toggle--interactive')
    await control.trigger('click')

    expect(wrapper.emitted('change-mode')).toEqual([['chat']])
  })
})
