import { afterEach, describe, expect, it, vi } from 'vitest'

import { createHttpASRAdapter } from '../src/services/voice/httpASRAdapter.js'
import { createHttpTTSAdapter } from '../src/services/voice/httpTTSAdapter.js'


describe('HTTP Voice adapters', () => {
  afterEach(() => {
    delete window.voice
    delete window.companion
  })

  it('uses the standalone window.voice bridge by default', async () => {
    const audio = new Blob(['voice'], { type: 'audio/webm' })
    const transcribe = vi.fn().mockResolvedValue('standalone transcript')
    window.voice = { transcribe }
    window.companion = {
      voice: { transcribe: vi.fn().mockRejectedValue(new Error('legacy')) },
    }

    const adapter = createHttpASRAdapter()

    await expect(adapter.transcribe(audio)).resolves.toBe('standalone transcript')
    expect(transcribe).toHaveBeenCalledWith(audio)
  })

  it('delegates ASR audio only through the preload voice API', async () => {
    const audio = new Blob(['voice'], { type: 'audio/webm' })
    const voiceApi = { transcribe: vi.fn().mockResolvedValue('hello') }
    const adapter = createHttpASRAdapter({ voiceApi })

    await expect(adapter.transcribe(audio)).resolves.toBe('hello')
    expect(voiceApi.transcribe).toHaveBeenCalledWith(audio)
  })

  it('delegates TTS text only through the preload voice API', async () => {
    const voiceApi = {
      synthesize: vi.fn().mockResolvedValue('data:audio/wav;base64,UklGRg=='),
    }
    const adapter = createHttpTTSAdapter({ voiceApi })

    await expect(adapter.synthesize('reply')).resolves.toContain('data:audio/wav')
    expect(voiceApi.synthesize).toHaveBeenCalledWith('reply')
  })

  it('passes optional voice context through the TTS adapter', async () => {
    const voiceApi = { synthesize: vi.fn().mockResolvedValue('audio') }
    const adapter = createHttpTTSAdapter({ voiceApi })
    const context = { style: { tone: 'bright' } }

    await adapter.synthesize('reply', context)

    expect(voiceApi.synthesize).toHaveBeenCalledWith('reply', context)
  })
})
