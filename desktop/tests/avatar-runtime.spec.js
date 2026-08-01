import { describe, expect, it } from 'vitest'

import {
  createAvatarRuntimeSnapshot,
  isAvatarRuntimeSnapshot,
} from '../src/types/avatarRuntime.js'


describe('AvatarRuntimeSnapshot', () => {
  it('creates the immutable default runtime state', () => {
    const snapshot = createAvatarRuntimeSnapshot()

    expect(snapshot).toMatchObject({
      status: 'idle',
      expression: 'neutral',
      emotion: 'neutral',
      action: 'none',
    })
    expect(Object.isFrozen(snapshot)).toBe(true)
    expect(new Date(snapshot.updatedAt).toISOString()).toBe(snapshot.updatedAt)
  })

  it('creates a complete custom snapshot without retaining extra fields', () => {
    const snapshot = createAvatarRuntimeSnapshot({
      status: 'speaking',
      expression: 'happy',
      emotion: 'happy',
      action: 'wave',
      updatedAt: '2026-07-31T12:00:00.000Z',
      ignored: true,
    })

    expect(snapshot).toEqual({
      status: 'speaking',
      expression: 'happy',
      emotion: 'happy',
      action: 'wave',
      updatedAt: '2026-07-31T12:00:00.000Z',
    })
  })

  it('rejects a timestamp that is not canonical UTC ISO', () => {
    expect(() => createAvatarRuntimeSnapshot({
      updatedAt: '2026-07-31T20:00:00+08:00',
    })).toThrow('Avatar runtime updatedAt must be a UTC ISO string')
  })

  it('accepts the Voice listening lifecycle status', () => {
    const snapshot = createAvatarRuntimeSnapshot({ status: 'listening' })

    expect(snapshot.status).toBe('listening')
    expect(isAvatarRuntimeSnapshot(snapshot)).toBe(true)
  })
})
