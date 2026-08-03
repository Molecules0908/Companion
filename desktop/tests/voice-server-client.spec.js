import { describe, expect, it, vi } from 'vitest'

import { createVoiceServerClient } from '../electron/voice_server_client.js'


function createPcmWav() {
  const bytes = Buffer.alloc(46)
  bytes.write('RIFF', 0)
  bytes.writeUInt32LE(38, 4)
  bytes.write('WAVE', 8)
  bytes.write('fmt ', 12)
  bytes.writeUInt32LE(16, 16)
  bytes.writeUInt16LE(1, 20)
  bytes.writeUInt16LE(1, 22)
  bytes.writeUInt32LE(16_000, 24)
  bytes.writeUInt32LE(32_000, 28)
  bytes.writeUInt16LE(2, 32)
  bytes.writeUInt16LE(16, 34)
  bytes.write('data', 36)
  bytes.writeUInt32LE(2, 40)
  return bytes
}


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
      createPcmWav(),
      { status: 200, headers: { 'content-type': 'audio/wav' } },
    ))
    const client = createVoiceServerClient({
      baseUrl: 'http://voice.local', fetchImpl,
    })

    await expect(client.synthesize('hello')).resolves.toMatch(
      /^data:audio\/wav;base64,/,
    )
    const [url, options] = fetchImpl.mock.calls[0]
    expect(url).toBe('http://voice.local/tts')
    expect(options.method).toBe('POST')
    expect(JSON.parse(options.body)).toEqual({ text: 'hello' })
  })

  it('maps optional Backend voice context to the TTS request', async () => {
    const fetchImpl = vi.fn().mockResolvedValue(new Response(
      createPcmWav(),
      { status: 200, headers: { 'content-type': 'audio/wav' } },
    ))
    const client = createVoiceServerClient({ fetchImpl })
    const voiceContext = {
      profile: { voice_id: 'default' },
      style: { tone: 'warm', speaking_rate: 0.5 },
    }

    await client.synthesize('hello', voiceContext)

    expect(JSON.parse(fetchImpl.mock.calls[0][1].body)).toEqual({
      text: 'hello',
      voice_profile: voiceContext.profile,
      voice_style: voiceContext.style,
    })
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

  it('rejects an audio response without WAV bytes', async () => {
    const client = createVoiceServerClient({
      fetchImpl: vi.fn().mockResolvedValue(new Response(
        new TextEncoder().encode('RIFFjunk'), {
        status: 200, headers: { 'content-type': 'audio/wav' },
      })),
    })

    await expect(client.synthesize('hello')).rejects.toThrow(
      'Voice Server returned invalid WAV audio',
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
