import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import VoiceButton from '../src/components/VoiceButton.vue'


describe('VoiceButton', () => {
  it('emits activate from a minimal no-drag control', async () => {
    const wrapper = mount(VoiceButton)

    await wrapper.get('button').trigger('click')

    expect(wrapper.emitted('activate')).toHaveLength(1)
    expect(wrapper.get('button').classes()).toContain('voice-button--interactive')
  })

  it('does not activate while disabled', async () => {
    const wrapper = mount(VoiceButton, { props: { disabled: true } })

    await wrapper.get('button').trigger('click')

    expect(wrapper.emitted('activate')).toBeUndefined()
  })

  it.each([
    ['idle', 'Start voice input'],
    ['recording', 'Stop voice input'],
    ['processing', 'Processing voice input'],
  ])('renders the %s state contract', (state, label) => {
    const wrapper = mount(VoiceButton, { props: { state } })

    expect(wrapper.attributes('data-voice-state')).toBe(state)
    expect(wrapper.get('button').attributes('aria-label')).toBe(label)
    expect(wrapper.get('button').classes()).toContain(`voice-button--${state}`)
  })

  it.each([
    ['starting', 'Voice server starting'],
    ['offline', 'Voice server offline'],
    ['error', 'Voice server error'],
  ])('shows and disables the %s Voice Server state', (serverStatus, label) => {
    const wrapper = mount(VoiceButton, { props: { serverStatus } })

    expect(wrapper.attributes('data-voice-server-status')).toBe(serverStatus)
    expect(wrapper.attributes('aria-label')).toBe(label)
    expect(wrapper.attributes()).toHaveProperty('disabled')
  })

  it('keeps voice interaction available when the server is ready', () => {
    const wrapper = mount(VoiceButton, { props: { serverStatus: 'ready' } })

    expect(wrapper.attributes('data-voice-server-status')).toBe('ready')
    expect(wrapper.attributes()).not.toHaveProperty('disabled')
  })

  it('keeps the stop control available if the server fails during recording', () => {
    const wrapper = mount(VoiceButton, {
      props: { state: 'recording', serverStatus: 'offline' },
    })

    expect(wrapper.attributes()).not.toHaveProperty('disabled')
    expect(wrapper.attributes('aria-label')).toBe('Stop voice input')
  })
})
