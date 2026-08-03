import { describe, expect, it, vi } from 'vitest'

import { createAvatarRuntimeStore } from '../src/services/avatarRuntimeStore.js'


describe('AvatarRuntimeStore', () => {
  it('returns a frozen default snapshot', () => {
    const store = createAvatarRuntimeStore()

    expect(store.getSnapshot()).toMatchObject({
      status: 'idle', expression: 'neutral', emotion: 'neutral', action: 'none',
    })
    expect(Object.isFrozen(store.getSnapshot())).toBe(true)
  })

  it('replaces the snapshot on update and preserves omitted display fields', () => {
    const store = createAvatarRuntimeStore({
      now: () => '2026-07-31T12:00:00.000Z',
    })
    const previous = store.getSnapshot()

    const next = store.update({ status: 'thinking', expression: 'thinking' })

    expect(next).not.toBe(previous)
    expect(next).toEqual({
      status: 'thinking',
      expression: 'thinking',
      emotion: 'neutral',
      action: 'none',
      updatedAt: '2026-07-31T12:00:00.000Z',
    })
    expect(store.getSnapshot()).toBe(next)
  })

  it('notifies subscribers and supports unsubscribe', () => {
    const store = createAvatarRuntimeStore()
    const listener = vi.fn()
    const unsubscribe = store.subscribe(listener)

    const first = store.update({ action: 'wave' })
    unsubscribe()
    unsubscribe()
    store.update({ action: 'none' })

    expect(listener).toHaveBeenCalledOnce()
    expect(listener).toHaveBeenCalledWith(first)
  })

  it('clears every listener on dispose', () => {
    const store = createAvatarRuntimeStore()
    const listener = vi.fn()
    store.subscribe(listener)

    store.dispose()
    store.update({ status: 'speaking' })

    expect(listener).not.toHaveBeenCalled()
  })

  it('publishes every new Renderer snapshot to the internal bridge', () => {
    const publishSnapshot = vi.fn()
    const store = createAvatarRuntimeStore({ publishSnapshot })

    const next = store.update({ status: 'thinking', expression: 'thinking' })

    expect(publishSnapshot).toHaveBeenCalledOnce()
    expect(publishSnapshot).toHaveBeenCalledWith(next)
  })
})
