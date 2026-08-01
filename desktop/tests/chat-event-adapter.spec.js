import { describe, expect, it, vi } from 'vitest'

import { createChatEventAdapter } from '../src/services/avatar/chatEventAdapter.js'


const createSource = () => ({ emit: vi.fn() })

describe('ChatEventAdapter', () => {
  it('converts message sent and chat finished behavior into events', () => {
    const source = createSource()
    const adapter = createChatEventAdapter({ eventSource: source })

    adapter.onMessageSent()
    adapter.onChatFinished()

    expect(source.emit.mock.calls.map(([event]) => event.type)).toEqual([
      'message_sent',
      'chat_finished',
    ])
  })

  it('converts an assistant reply without changing its text', () => {
    const source = createSource()
    const adapter = createChatEventAdapter({ eventSource: source })

    const event = adapter.onAssistantReply('你好，Companion')

    expect(event).toMatchObject({
      type: 'assistant_reply',
      payload: { text: '你好，Companion' },
    })
    expect(Object.isFrozen(event)).toBe(true)
    expect(source.emit).toHaveBeenCalledWith(event)
  })

  it('converts request failure into data without retaining the Error', () => {
    const source = createSource()
    const adapter = createChatEventAdapter({ eventSource: source })

    const event = adapter.onRequestFailed(new Error('offline'))

    expect(event).toMatchObject({
      type: 'request_failed',
      payload: { message: 'offline' },
    })
  })

  it('rejects empty assistant replies and invalid errors', () => {
    const adapter = createChatEventAdapter({ eventSource: createSource() })

    expect(() => adapter.onAssistantReply('   ')).toThrow(
      'Assistant reply text must not be empty',
    )
    expect(() => adapter.onRequestFailed('offline')).toThrow(
      'Request failure must be an Error',
    )
  })
})
