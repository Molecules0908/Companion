import { afterEach, describe, expect, it, vi } from 'vitest'

import { createAvatarStateMachine } from '../src/services/avatarStateMachine.js'


const backendState = {
  status: 'idle',
  expression: 'neutral',
  action: 'none',
}

describe('AvatarStateMachine', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('uses immutable AvatarState snapshots', () => {
    const machine = createAvatarStateMachine({ initialState: backendState })

    expect(machine.getState()).toEqual(backendState)
    expect(Object.isFrozen(machine.getState())).toBe(true)
  })

  it('transitions thinking to speaking to happy and restores Backend state', () => {
    vi.useFakeTimers()
    const machine = createAvatarStateMachine({ initialState: backendState })

    machine.enterThinking()
    expect(machine.getState()).toEqual({
      status: 'thinking', expression: 'thinking', action: 'none',
    })
    machine.enterSpeaking()
    expect(machine.getState()).toEqual({
      status: 'speaking', expression: 'neutral', action: 'none',
    })
    machine.enterHappy()
    expect(machine.getState()).toEqual({
      status: 'idle', expression: 'happy', action: 'wave',
    })

    vi.advanceTimersByTime(800)
    expect(machine.getState()).toEqual(backendState)
  })

  it('clears an older temporary-state timer', () => {
    vi.useFakeTimers()
    const machine = createAvatarStateMachine({ initialState: backendState })

    machine.enterHappy()
    vi.advanceTimersByTime(400)
    machine.enterConcerned()
    vi.advanceTimersByTime(1100)

    expect(machine.getState().expression).toBe('concerned')
    vi.advanceTimersByTime(400)
    expect(machine.getState()).toEqual(backendState)
  })

  it('updates Backend state without interrupting a temporary state', () => {
    vi.useFakeTimers()
    const machine = createAvatarStateMachine({ initialState: backendState })
    const nextBackend = {
      status: 'idle', expression: 'happy', action: 'nod',
    }

    machine.enterConcerned()
    machine.setBackendState(nextBackend)
    expect(machine.getState().expression).toBe('concerned')

    vi.advanceTimersByTime(1500)
    expect(machine.getState()).toEqual(nextBackend)
  })

  it('uses a local idle state and can restore Backend state', () => {
    const machine = createAvatarStateMachine({
      initialState: { status: 'idle', expression: 'happy', action: 'wave' },
    })

    machine.enterIdle()
    expect(machine.getState()).toEqual(backendState)
    machine.restoreBackendState()
    expect(machine.getState()).toEqual({
      status: 'idle', expression: 'happy', action: 'wave',
    })
  })

  it('clears lifecycle timers when disposed', () => {
    vi.useFakeTimers()
    const onStateChange = vi.fn()
    const machine = createAvatarStateMachine({
      initialState: backendState,
      onStateChange,
    })
    machine.enterHappy()
    onStateChange.mockClear()

    machine.dispose()
    vi.advanceTimersByTime(800)

    expect(onStateChange).not.toHaveBeenCalled()
  })

  it('composes reply emotion with the speaking lifecycle', () => {
    const machine = createAvatarStateMachine({ initialState: backendState })

    machine.setEmotion('happy')
    machine.enterSpeaking()

    expect(machine.getEmotion()).toBe('happy')
    expect(machine.getState()).toEqual({
      status: 'speaking', expression: 'happy', action: 'none',
    })
  })

  it('keeps reply emotion for 800ms after finishing then restores Backend', () => {
    vi.useFakeTimers()
    const machine = createAvatarStateMachine({ initialState: backendState })
    machine.setEmotion('comfort')
    machine.enterSpeaking()

    machine.finishReply()
    expect(machine.getState().expression).toBe('concerned')
    vi.advanceTimersByTime(799)
    expect(machine.getEmotion()).toBe('comfort')
    vi.advanceTimersByTime(1)

    expect(machine.getEmotion()).toBe('neutral')
    expect(machine.getState()).toEqual(backendState)
  })

  it('replaces old emotion and cancels its clear timer', () => {
    vi.useFakeTimers()
    const machine = createAvatarStateMachine({ initialState: backendState })
    machine.setEmotion('happy')
    machine.finishReply()
    vi.advanceTimersByTime(400)

    machine.setEmotion('excited')
    vi.advanceTimersByTime(400)

    expect(machine.getEmotion()).toBe('excited')
    expect(machine.getState().expression).toBe('happy')
  })

  it('lets a new thinking lifecycle override retained reply emotion', () => {
    vi.useFakeTimers()
    const machine = createAvatarStateMachine({ initialState: backendState })
    machine.setEmotion('happy')
    machine.enterSpeaking()
    machine.finishReply()

    machine.enterThinking()

    expect(machine.getState()).toEqual({
      status: 'thinking', expression: 'thinking', action: 'none',
    })
  })

  it('uses explicit neutral reply emotion instead of stale Backend expression', () => {
    const machine = createAvatarStateMachine({
      initialState: { status: 'idle', expression: 'happy', action: 'none' },
    })

    machine.setEmotion('neutral')
    machine.enterSpeaking()
    machine.finishReply()

    expect(machine.getState()).toEqual({
      status: 'idle', expression: 'neutral', action: 'none',
    })
  })
})
