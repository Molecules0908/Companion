import { describe, expect, it, vi } from 'vitest'

import { createVoiceServerClient } from '../electron/voice_server_client.js'


describe('VoiceServerClient', () => {
  it('validates the v0.64 health contract', async () => {
    const fetchImpl = vi.fn().mockResolvedValue(new Response(JSON.stringify({
      status: 'ok', service: 'voice-server', version: '0.64',
    }), { status: 200, headers: { 'content-type': 'application/json' } }))
    const client = createVoiceServerClient({ fetchImpl })

    await expect(client.checkHealth()).resolves.toBe(true)
    expect(fetchImpl.mock.calls[0][0]).toBe('http://127.0.0.1:8001/health')
  })

  it('reports false for unavailable or invalid health responses', async () => {
    const invalid = createVoiceServerClient({
      fetchImpl: vi.fn().mockResolvedValue(new Response(
        JSON.stringify({ status: 'ok', service: 'other' }),
        { status: 200, headers: { 'content-type': 'application/json' } },
      )),
    })
    const unavailable = createVoiceServerClient({
      fetchImpl: vi.fn().mockRejectedValue(new TypeError('offline')),
    })

    await expect(invalid.checkHealth()).resolves.toBe(false)
    await expect(unavailable.checkHealth()).resolves.toBe(false)
  })

  it('posts audio as the approved multipart field', async () => {
    const fetchImpl = vi.fn().mockResolvedValue(new Response(
      JSON.stringify({ text: 'recognized text' }),
      { status: 200, headers: { 'content-type': 'application/json' } },
    ))
    const client = createVoiceServerClient({
      baseUrl: 'http://voice.local/', fetchImpl,
    })

    await expect(client.transcribe({
      bytes: new Uint8Array([1, 2, 3]),
      contentType: 'audio/webm',
      filename: 'recording.webm',
    })).resolves.toBe('recognized text')

    const [url, options] = fetchImpl.mock.calls[0]
    expect(url).toBe('http://voice.local/asr')
    expect(options.method).toBe('POST')
    expect(options.body).toBeInstanceOf(FormData)
    expect(options.body.get('audio')).toBeInstanceOf(Blob)
  })

  it('posts text and converts the audio response to a data URL', async () => {
    const fetchImpl = vi.fn().mockResolvedValue(new Response(
      new Uint8Array([82, 73, 70, 70]),
      { status: 200, headers: { 'content-type': 'audio/wav' } },
    ))
    const client = createVoiceServerClient({
      baseUrl: 'http://voice.local', fetchImpl,
    })

    await expect(client.synthesize('hello')).resolves.toBe(
      'data:audio/wav;base64,UklGRg==',
    )
    const [url, options] = fetchImpl.mock.calls[0]
    expect(url).toBe('http://voice.local/tts')
    expect(options.method).toBe('POST')
    expect(JSON.parse(options.body)).toEqual({ text: 'hello' })
  })

  it('rejects HTTP and malformed responses explicitly', async () => {
    const failing = createVoiceServerClient({
      fetchImpl: vi.fn().mockResolvedValue(new Response('', { status: 503 })),
    })
    await expect(failing.transcribe({
      bytes: new Uint8Array([1]), contentType: 'audio/webm',
    })).rejects.toThrow('Voice Server request failed with status 503')

    const malformed = createVoiceServerClient({
      fetchImpl: vi.fn().mockResolvedValue(new Response(
        JSON.stringify({ result: 'missing text' }),
        { status: 200, headers: { 'content-type': 'application/json' } },
      )),
    })
    await expect(malformed.transcribe({
      bytes: new Uint8Array([1]), contentType: 'audio/webm',
    })).rejects.toThrow('Voice Server returned an invalid ASR response')
  })

  it('times out without leaving the request pending', async () => {
    const fetchImpl = vi.fn((_url, { signal }) => new Promise((_resolve, reject) => {
      signal.addEventListener('abort', () => reject(signal.reason))
    }))
    const client = createVoiceServerClient({ fetchImpl, timeoutMs: 1 })

    await expect(client.synthesize('hello')).rejects.toThrow(
      'Voice Server request timed out',
    )
  })

  it('rejects a non-audio TTS response', async () => {
    const client = createVoiceServerClient({
      fetchImpl: vi.fn().mockResolvedValue(new Response('not audio', {
        status: 200, headers: { 'content-type': 'text/plain' },
      })),
    })

    await expect(client.synthesize('hello')).rejects.toThrow(
      'Voice Server returned an invalid TTS response',
    )
  })

  it('reports network failures with Voice Server context', async () => {
    const client = createVoiceServerClient({
      fetchImpl: vi.fn().mockRejectedValue(new TypeError('fetch failed')),
    })

    await expect(client.synthesize('hello')).rejects.toThrow(
      'Voice Server network request failed: fetch failed',
    )
  })
})
