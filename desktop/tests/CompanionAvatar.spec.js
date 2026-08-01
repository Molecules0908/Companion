import { mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'

import concernedAvatar from '../src/assets/avatar/concerned.png'
import happyAvatar from '../src/assets/avatar/happy.png'
import idleAvatar from '../src/assets/avatar/idle.png'
import thinkingAvatar from '../src/assets/avatar/thinking.png'
import CompanionAvatar from '../src/components/CompanionAvatar.vue'
import { createAvatarRuntimeStore } from '../src/services/avatarRuntimeStore.js'


const createState = (expression) => ({
  status: expression === 'thinking' ? 'thinking' : 'idle',
  expression,
  action: expression === 'happy' ? 'wave' : 'none',
})

describe('CompanionAvatar', () => {
  it('uses the default AvatarState when no prop is provided', () => {
    const wrapper = mount(CompanionAvatar)

    expect(wrapper.attributes('data-avatar-status')).toBe('idle')
    expect(wrapper.attributes('data-avatar-expression')).toBe('neutral')
    expect(wrapper.attributes('data-avatar-action')).toBe('none')
    expect(wrapper.get('img').attributes('src')).toBe(idleAvatar)
  })

  it.each([
    ['neutral', idleAvatar],
    ['happy', happyAvatar],
    ['thinking', thinkingAvatar],
    ['concerned', concernedAvatar],
  ])('maps the %s expression to its image', (expression, expectedImage) => {
    const wrapper = mount(CompanionAvatar, {
      props: {
        avatarState: createState(expression),
      },
    })

    expect(wrapper.get('img').attributes('src')).toBe(expectedImage)
    expect(wrapper.attributes('data-avatar-expression')).toBe(expression)
  })

  it('falls back to idle for an unknown expression', () => {
    const wrapper = mount(CompanionAvatar, {
      props: {
        avatarState: createState('unknown'),
      },
    })

    expect(wrapper.get('img').attributes('src')).toBe(idleAvatar)
  })

  it('keeps the avatar surface draggable', () => {
    const wrapper = mount(CompanionAvatar)

    expect(wrapper.classes()).toContain('companion-avatar--draggable')
  })

  it('adds lifecycle, expression, and action animation classes', () => {
    const wrapper = mount(CompanionAvatar, {
      props: {
        avatarState: {
          status: 'speaking',
          expression: 'happy',
          action: 'wave',
        },
      },
    })

    expect(wrapper.classes()).toEqual(expect.arrayContaining([
      'avatar--speaking',
      'avatar--happy',
      'avatar--action-wave',
    ]))
  })

  it('adds internal emotion classes without changing AvatarState fields', () => {
    const state = {
      status: 'speaking', expression: 'neutral', action: 'nod',
    }
    const wrapper = mount(CompanionAvatar, {
      props: { avatarState: state, emotion: 'comfort' },
    })

    expect(wrapper.classes()).toEqual(expect.arrayContaining([
      'avatar--status-speaking',
      'avatar--emotion-comfort',
      'avatar--action-nod',
    ]))
    expect(wrapper.props('avatarState')).toEqual(state)
  })

  it('subscribes to and renders the runtime snapshot', async () => {
    const runtimeStore = createAvatarRuntimeStore()
    const wrapper = mount(CompanionAvatar, { props: { runtimeStore } })

    runtimeStore.update({
      status: 'speaking',
      expression: 'happy',
      emotion: 'excited',
      action: 'nod',
    })
    await wrapper.vm.$nextTick()

    expect(wrapper.attributes('data-avatar-status')).toBe('speaking')
    expect(wrapper.attributes('data-avatar-expression')).toBe('happy')
    expect(wrapper.attributes('data-avatar-action')).toBe('nod')
    expect(wrapper.classes()).toContain('avatar--emotion-excited')
  })

  it('unsubscribes from the runtime store when unmounted', () => {
    const unsubscribe = vi.fn()
    const runtimeStore = {
      getSnapshot: () => ({
        status: 'idle', expression: 'neutral', emotion: 'neutral', action: 'none',
      }),
      subscribe: vi.fn(() => unsubscribe),
    }
    const wrapper = mount(CompanionAvatar, { props: { runtimeStore } })

    wrapper.unmount()

    expect(runtimeStore.subscribe).toHaveBeenCalledOnce()
    expect(unsubscribe).toHaveBeenCalledOnce()
  })
})
