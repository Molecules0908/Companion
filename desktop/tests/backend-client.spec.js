import { describe, expect, it, vi } from 'vitest'

import {
  createBackendClient,
  DEFAULT_BACKEND_URL,
  DEFAULT_USER_ID,
} from '../electron/backend_client.js'


describe('Desktop backend client', () => {
  it('posts the desktop user and message to the configured chat endpoint', async () => {
    const response = {
      reply: '你好',
      avatar_state: {
        status: 'idle',
        expression: 'happy',
        action: 'wave',
      },
    }
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue(response),
    })
    const client = createBackendClient({
      baseUrl: 'http://127.0.0.1:9000/',
      fetchImpl,
    })

    await expect(
      client.sendMessage({ message: '测试消息' }),
    ).resolves.toEqual(response)
    expect(fetchImpl).toHaveBeenCalledWith(
      'http://127.0.0.1:9000/chat',
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          user_id: 'desktop-user',
          message: '测试消息',
        }),
      },
    )
  })

  it('includes conversation_id only when a session exists', async () => {
    const fetchImpl = vi.fn().mockResolvedValue({
      ok: true,
      json: vi.fn().mockResolvedValue({ reply: '继续' }),
    })
    const client = createBackendClient({ fetchImpl })

    await client.sendMessage({
      message: '继续聊',
      conversationId: 'conversation-42',
    })

    const request = fetchImpl.mock.calls[0][1]
    expect(JSON.parse(request.body)).toEqual({
      user_id: 'desktop-user',
      message: '继续聊',
      conversation_id: 'conversation-42',
    })
  })

  it('uses the approved default configuration', () => {
    expect(DEFAULT_BACKEND_URL).toBe('http://localhost:8000')
    expect(DEFAULT_USER_ID).toBe('desktop-user')
  })

  it('propagates unsuccessful HTTP responses', async () => {
    const client = createBackendClient({
      fetchImpl: vi.fn().mockResolvedValue({
        ok: false,
        status: 503,
      }),
    })

    await expect(client.sendMessage({ message: '你好' })).rejects.toThrow(
      'Backend request failed with status 503',
    )
  })
})
