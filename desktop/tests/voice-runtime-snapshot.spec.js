import { describe, expect, it } from 'vitest'

import { createVoiceRuntimeSnapshot } from '../electron/voice_runtime_snapshot.js'


describe('VoiceRuntimeSnapshot', () => {
  it('creates the immutable default offline snapshot', () => {
    const snapshot = createVoiceRuntimeSnapshot()

    expect(snapshot).toEqual({
      status: 'offline',
      pid: null,
      uptime: 0,
      version: '0.64',
      lastHealthCheck: null,
      restartCount: 0,
      lastError: null,
    })
    expect(Object.isFrozen(snapshot)).toBe(true)
  })

  it('accepts a complete valid snapshot', () => {
    expect(createVoiceRuntimeSnapshot({
      status: 'ready',
      pid: 4321,
      uptime: 12_500,
      lastHealthCheck: '2026-08-01T05:30:00.000Z',
      restartCount: 2,
      lastError: 'previous health failure',
    })).toMatchObject({ status: 'ready', pid: 4321, uptime: 12_500 })
  })

  it.each([
    [{ status: 'unknown' }, 'Invalid Voice runtime status'],
    [{ pid: 0 }, 'Voice runtime pid must be a positive integer or null'],
    [{ uptime: -1 }, 'Voice runtime uptime must be a non-negative number'],
    [{ version: '0.63' }, 'Voice runtime version must be 0.64'],
    [{ lastHealthCheck: 'not-a-date' }, 'lastHealthCheck must be a UTC ISO string or null'],
    [{ restartCount: -1 }, 'restartCount must be a non-negative integer'],
    [{ lastError: 500 }, 'lastError must be a string or null'],
  ])('rejects invalid fields in %o', (overrides, message) => {
    expect(() => createVoiceRuntimeSnapshot(overrides)).toThrow(message)
  })
})
