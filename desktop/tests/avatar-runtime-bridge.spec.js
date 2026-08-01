import { describe, expect, it, vi } from 'vitest'

import { createAvatarRuntimeBridge } from '../electron/avatar_runtime_bridge.js'


const snapshot = (overrides = {}) => ({
  status: 'idle',
  expression: 'neutral',
  emotion: 'neutral',
  action: 'none',
  updatedAt: '2026-07-31T12:00:00.000Z',
  ...overrides,
})

describe('AvatarRuntimeBridge', () => {
  it('stores an immutable defensive snapshot copy', () => {
    const bridge = createAvatarRuntimeBridge()
    const incoming = snapshot({ status: 'thinking', expression: 'thinking' })

    const stored = bridge.updateSnapshot(incoming)
    incoming.status = 'idle'

    expect(stored.status).toBe('thinking')
    expect(bridge.getSnapshot()).toBe(stored)
    expect(Object.isFrozen(stored)).toBe(true)
  })

  it('notifies subscribers and supports unsubscribe', () => {
    const bridge = createAvatarRuntimeBridge()
    const callback = vi.fn()
    const unsubscribe = bridge.subscribe(callback)

    const next = bridge.updateSnapshot(snapshot({ action: 'wave' }))
    unsubscribe()
    unsubscribe()
    bridge.updateSnapshot(snapshot({ action: 'none' }))

    expect(callback).toHaveBeenCalledOnce()
    expect(callback).toHaveBeenCalledWith(next)
  })

  it('rejects malformed Renderer snapshots', () => {
    const bridge = createAvatarRuntimeBridge()

    expect(() => bridge.updateSnapshot({ status: 'idle' })).toThrow(
      'Invalid AvatarRuntimeSnapshot',
    )
    expect(() => bridge.updateSnapshot(snapshot({ updatedAt: 'invalid' }))).toThrow(
      'Invalid AvatarRuntimeSnapshot',
    )
  })

  it('clears mirror subscriptions on dispose', () => {
    const bridge = createAvatarRuntimeBridge()
    const callback = vi.fn()
    bridge.subscribe(callback)

    bridge.dispose()
    bridge.updateSnapshot(snapshot())

    expect(callback).not.toHaveBeenCalled()
  })
})
