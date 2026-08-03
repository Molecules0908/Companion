import { describe, expect, it } from 'vitest'

import {
  AvatarEffectEventType,
  createAvatarEffectEvent,
} from '../src/types/avatarEffectEvent.js'


describe('AvatarEffectEvent', () => {
  it('creates an immutable event with a UTC ISO timestamp', () => {
    const sourcePayload = { text: 'hello' }
    const event = createAvatarEffectEvent({
      type: AvatarEffectEventType.ASSISTANT_REPLY,
      payload: sourcePayload,
      timestamp: '2026-07-31T12:00:00.000Z',
    })

    sourcePayload.text = 'changed'
    expect(event).toEqual({
      type: 'assistant_reply',
      payload: { text: 'hello' },
      timestamp: '2026-07-31T12:00:00.000Z',
    })
    expect(Object.isFrozen(event)).toBe(true)
    expect(Object.isFrozen(event.payload)).toBe(true)
    expect(new Date(event.timestamp).toISOString()).toBe(event.timestamp)
  })

  it('generates the current timestamp when omitted', () => {
    const event = createAvatarEffectEvent({ type: 'message_sent' })

    expect(new Date(event.timestamp).toISOString()).toBe(event.timestamp)
    expect(event.payload).toEqual({})
  })

  it('defensively freezes nested payload data', () => {
    const sourcePayload = {
      state: { status: 'idle' },
      actions: ['wave'],
    }
    const event = createAvatarEffectEvent({
      type: 'backend_state_updated',
      payload: sourcePayload,
    })

    sourcePayload.state.status = 'thinking'
    sourcePayload.actions.push('nod')

    expect(event.payload.state.status).toBe('idle')
    expect(event.payload.actions).toEqual(['wave'])
    expect(Object.isFrozen(event.payload.state)).toBe(true)
    expect(Object.isFrozen(event.payload.actions)).toBe(true)
  })

  it('rejects timestamps that are not canonical UTC ISO strings', () => {
    expect(() => createAvatarEffectEvent({
      type: 'message_sent',
      timestamp: '2026-07-31T20:00:00+08:00',
    })).toThrow('Avatar effect event timestamp must be a UTC ISO string')
    expect(() => createAvatarEffectEvent({
      type: 'message_sent',
      timestamp: 'not-a-date',
    })).toThrow('Avatar effect event timestamp must be a UTC ISO string')
  })

  it('rejects event types outside the whitelist', () => {
    expect(() => createAvatarEffectEvent({ type: 'camera_started' })).toThrow(
      'Unsupported avatar effect event: camera_started',
    )
  })
})
