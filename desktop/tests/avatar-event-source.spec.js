import { describe, expect, it, vi } from 'vitest'

import { createAvatarEventSource } from '../src/services/avatar/eventSource.js'
import { createAvatarEffectEvent } from '../src/types/avatarEffectEvent.js'


describe('AvatarEventSource', () => {
  it('forwards a valid AvatarEffectEvent to the controller', () => {
    const controller = { dispatch: vi.fn() }
    const source = createAvatarEventSource({ controller })
    const event = createAvatarEffectEvent({ type: 'message_sent' })

    source.emit(event)

    expect(controller.dispatch).toHaveBeenCalledWith(event)
  })

  it('creates consistent events for non-chat source adapters', () => {
    const controller = { dispatch: vi.fn() }
    const source = createAvatarEventSource({ controller })

    const event = source.emitType('backend_state_updated', {
      status: 'idle', expression: 'happy', action: 'wave',
    })

    expect(event).toMatchObject({
      type: 'backend_state_updated',
      payload: { status: 'idle', expression: 'happy', action: 'wave' },
    })
    expect(Object.isFrozen(event)).toBe(true)
    expect(controller.dispatch).toHaveBeenCalledWith(event)
  })

  it('rejects values that are not AvatarEffectEvents', () => {
    const source = createAvatarEventSource({
      controller: { dispatch: vi.fn() },
    })

    expect(() => source.emit({ type: 'message_sent', payload: {} })).toThrow(
      'AvatarEventSource requires an AvatarEffectEvent',
    )
  })
})
