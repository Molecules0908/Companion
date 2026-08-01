import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  createIdleManager,
  PresenceState,
} from '../src/services/idleManager.js'


describe('Idle manager', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('starts active and becomes idle after five minutes', () => {
    vi.useFakeTimers()
    const states = []
    const manager = createIdleManager({
      onStateChange: (state) => states.push(state),
    })

    expect(manager.getState()).toBe(PresenceState.ACTIVE)
    manager.start()
    vi.advanceTimersByTime(5 * 60 * 1000)

    expect(manager.getState()).toBe(PresenceState.IDLE)
    expect(states).toEqual([PresenceState.IDLE])
    manager.dispose()
  })

  it('returns to active when user activity is recorded', () => {
    vi.useFakeTimers()
    const states = []
    const manager = createIdleManager({
      onStateChange: (state) => states.push(state),
    })

    manager.start()
    vi.advanceTimersByTime(5 * 60 * 1000)
    manager.recordActivity()

    expect(manager.getState()).toBe(PresenceState.ACTIVE)
    expect(states).toEqual([
      PresenceState.IDLE,
      PresenceState.ACTIVE,
    ])
    manager.dispose()
  })
})
