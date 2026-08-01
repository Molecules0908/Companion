import { afterEach, describe, expect, it, vi } from 'vitest'

import { createAvatarEffectController } from '../src/services/avatarEffectController.js'
import { createAvatarRuntimeStore } from '../src/services/avatarRuntimeStore.js'
import { createAvatarEffectEvent } from '../src/types/avatarEffectEvent.js'


const event = (type, payload = {}) => createAvatarEffectEvent({ type, payload })

const createDependencies = () => ({
  stateMachine: {
    enterThinking: vi.fn(),
    enterListening: vi.fn(),
    setEmotion: vi.fn(),
    enterSpeaking: vi.fn(),
    finishReply: vi.fn(),
    clearEmotion: vi.fn(),
    enterConcerned: vi.fn(),
    enterIdle: vi.fn(),
    restoreBackendState: vi.fn(),
    setBackendState: vi.fn(),
    dispose: vi.fn(),
  },
  actionQueue: {
    enqueue: vi.fn(),
    dispose: vi.fn(),
  },
  emotionMapper: vi.fn().mockReturnValue('happy'),
})

describe('AvatarEffectController', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('maps message and assistant events in deterministic order', () => {
    const dependencies = createDependencies()
    const controller = createAvatarEffectController(dependencies)

    controller.dispatch(event('message_sent'))
    controller.dispatch(event('assistant_reply', { text: '太好了' }))

    expect(dependencies.stateMachine.enterThinking).toHaveBeenCalledOnce()
    expect(dependencies.emotionMapper).toHaveBeenCalledWith('太好了')
    expect(dependencies.stateMachine.setEmotion).toHaveBeenCalledWith('happy')
    expect(dependencies.stateMachine.setEmotion.mock.invocationCallOrder[0]).toBeLessThan(
      dependencies.stateMachine.enterSpeaking.mock.invocationCallOrder[0],
    )
  })

  it('maps lifecycle, failure, idle, and action events', () => {
    const dependencies = createDependencies()
    const controller = createAvatarEffectController(dependencies)

    controller.dispatch(event('chat_finished'))
    controller.dispatch(event('request_failed'))
    controller.dispatch(event('idle_enter'))
    controller.dispatch(event('idle_exit'))
    controller.dispatch(event('action_trigger', { action: 'nod' }))

    expect(dependencies.stateMachine.finishReply).toHaveBeenCalledOnce()
    expect(dependencies.stateMachine.clearEmotion).toHaveBeenCalledOnce()
    expect(dependencies.stateMachine.enterConcerned).toHaveBeenCalledOnce()
    expect(dependencies.stateMachine.enterIdle).toHaveBeenCalledOnce()
    expect(dependencies.stateMachine.restoreBackendState).toHaveBeenCalledOnce()
    expect(dependencies.actionQueue.enqueue).toHaveBeenCalledWith('nod')
  })

  it('consumes Backend action and stores a normalized base snapshot', () => {
    const dependencies = createDependencies()
    const controller = createAvatarEffectController(dependencies)

    controller.dispatch(event('backend_state_updated', {
      status: 'idle', expression: 'happy', action: 'wave',
    }))

    expect(dependencies.actionQueue.enqueue).toHaveBeenCalledWith('wave')
    expect(dependencies.stateMachine.setBackendState).toHaveBeenCalledWith({
      status: 'idle', expression: 'happy', action: 'none',
    })
  })

  it('rejects unknown event objects at the controller boundary', () => {
    const controller = createAvatarEffectController(createDependencies())

    expect(() => controller.dispatch({ type: 'unknown', payload: {} })).toThrow(
      'Unsupported avatar effect event: unknown',
    )
  })

  it('preserves existing lifecycle restoration through real dependencies', () => {
    vi.useFakeTimers()
    const states = []
    const controller = createAvatarEffectController({
      onStateChange: (state) => states.push(state),
    })

    controller.dispatch(event('backend_state_updated', {
      status: 'idle', expression: 'neutral', action: 'none',
    }))
    controller.dispatch(event('message_sent'))
    controller.dispatch(event('assistant_reply', { text: '太好了' }))
    controller.dispatch(event('chat_finished'))
    vi.advanceTimersByTime(800)

    expect(states.at(-1)).toEqual({
      status: 'idle', expression: 'neutral', action: 'none',
    })
  })

  it('owns disposal of both lower-level services', () => {
    const dependencies = createDependencies()
    const controller = createAvatarEffectController(dependencies)

    controller.dispose()

    expect(dependencies.stateMachine.dispose).toHaveBeenCalledOnce()
    expect(dependencies.actionQueue.dispose).toHaveBeenCalledOnce()
  })

  it('publishes the final lifecycle, emotion, and action snapshot', () => {
    vi.useFakeTimers()
    const runtimeStore = createAvatarRuntimeStore()
    const controller = createAvatarEffectController({
      runtimeStore,
      emotionMapper: () => 'happy',
    })

    controller.dispatch(event('message_sent'))
    expect(runtimeStore.getSnapshot()).toMatchObject({
      status: 'thinking', expression: 'thinking', emotion: 'neutral', action: 'none',
    })

    controller.dispatch(event('assistant_reply', { text: 'great' }))
    expect(runtimeStore.getSnapshot()).toMatchObject({
      status: 'speaking', expression: 'happy', emotion: 'happy', action: 'none',
    })

    controller.dispatch(event('action_trigger', { action: 'wave' }))
    expect(runtimeStore.getSnapshot().action).toBe('wave')
    vi.advanceTimersByTime(500)
    expect(runtimeStore.getSnapshot().action).toBe('none')
  })

  it('publishes Backend restoration after a temporary reply effect', () => {
    vi.useFakeTimers()
    const runtimeStore = createAvatarRuntimeStore()
    const controller = createAvatarEffectController({
      runtimeStore,
      emotionMapper: () => 'happy',
    })
    controller.dispatch(event('backend_state_updated', {
      status: 'idle', expression: 'neutral', action: 'none',
    }))
    controller.dispatch(event('assistant_reply', { text: 'great' }))
    controller.dispatch(event('chat_finished'))

    vi.advanceTimersByTime(800)

    expect(runtimeStore.getSnapshot()).toMatchObject({
      status: 'idle', expression: 'neutral', emotion: 'neutral', action: 'none',
    })
  })

  it('maps Voice input and speech lifecycle into runtime snapshots', () => {
    const runtimeStore = createAvatarRuntimeStore()
    const controller = createAvatarEffectController({ runtimeStore })

    controller.dispatch(event('voice_input_started'))
    expect(runtimeStore.getSnapshot()).toMatchObject({
      status: 'listening', expression: 'neutral', action: 'none',
    })

    controller.dispatch(event('voice_input_finished'))
    expect(runtimeStore.getSnapshot().status).toBe('idle')

    controller.dispatch(event('speech_started'))
    expect(runtimeStore.getSnapshot().status).toBe('speaking')

    controller.dispatch(event('speech_finished'))
    expect(runtimeStore.getSnapshot().status).toBe('idle')
  })
})
