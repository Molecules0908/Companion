import { describe, expect, it } from 'vitest'

import { createMessage, MessageRole } from '../src/types/message.js'


describe('Message model', () => {
  it('creates a stable user message shape', () => {
    const timestamp = new Date('2026-07-31T10:00:00.000Z')
    const message = createMessage({
      id: 'message-1',
      role: MessageRole.USER,
      content: 'hello',
      timestamp,
    })

    expect(message).toEqual({
      id: 'message-1',
      role: 'user',
      content: 'hello',
      timestamp,
    })
  })

  it('generates an id and timestamp for an assistant message', () => {
    const message = createMessage({
      role: MessageRole.ASSISTANT,
      content: 'reply',
    })

    expect(message.id).toBeTypeOf('string')
    expect(message.id).not.toBe('')
    expect(message.timestamp).toBeInstanceOf(Date)
  })

  it('rejects roles outside the UI contract', () => {
    expect(() => createMessage({
      role: 'system',
      content: 'hidden',
    })).toThrow('Unsupported message role: system')
  })
})
