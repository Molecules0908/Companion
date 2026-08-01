import { describe, expect, it, vi } from 'vitest'

import {
  createASRAdapter,
  createMockASRAdapter,
} from '../src/services/voice/asrAdapter.js'
import {
  createMockTTSAdapter,
  createTTSAdapter,
} from '../src/services/voice/ttsAdapter.js'


describe('Voice adapters', () => {
  it('delegates ASR transcription without changing the audio source', async () => {
    const transcribe = vi.fn().mockResolvedValue('recognized text')
    const adapter = createASRAdapter({ transcribe })
    const audio = { source: 'microphone' }

    await expect(adapter.transcribe(audio)).resolves.toBe('recognized text')
    expect(transcribe).toHaveBeenCalledWith(audio)
  })

  it('provides deterministic mock ASR output', async () => {
    const adapter = createMockASRAdapter({ transcript: 'mock voice input' })

    await expect(adapter.transcribe(new Uint8Array())).resolves.toBe(
      'mock voice input',
    )
  })

  it('delegates TTS synthesis without changing the text', async () => {
    const synthesize = vi.fn().mockResolvedValue('audio://reply')
    const adapter = createTTSAdapter({ synthesize })

    await expect(adapter.synthesize('hello')).resolves.toBe('audio://reply')
    expect(synthesize).toHaveBeenCalledWith('hello')
  })

  it('provides deterministic mock TTS output', async () => {
    const adapter = createMockTTSAdapter({ audioSource: 'mock://speech' })

    await expect(adapter.synthesize('hello')).resolves.toBe('mock://speech')
  })

  it('rejects adapter configurations without their required operation', () => {
    expect(() => createASRAdapter({})).toThrow(
      'ASR adapter requires a transcribe function',
    )
    expect(() => createTTSAdapter({})).toThrow(
      'TTS adapter requires a synthesize function',
    )
  })
})
