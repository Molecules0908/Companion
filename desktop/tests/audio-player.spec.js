import { describe, expect, it, vi } from 'vitest'

import { createAudioPlayer } from '../src/services/voice/audioPlayer.js'


function createAudioFactory() {
  const instances = []
  const createAudio = vi.fn((source) => {
    const audio = {
      source,
      currentTime: 0,
      pause: vi.fn(),
      play: vi.fn().mockResolvedValue(undefined),
      onended: null,
      onerror: null,
    }
    instances.push(audio)
    return audio
  })
  return { createAudio, instances }
}

describe('AudioPlayer', () => {
  it('resolves play only after the audio ends', async () => {
    const { createAudio, instances } = createAudioFactory()
    const player = createAudioPlayer({ createAudio })

    const completion = player.play('audio://reply')
    await Promise.resolve()
    expect(player.isPlaying()).toBe(true)
    instances[0].onended()

    await expect(completion).resolves.toEqual({ completed: true })
    expect(player.isPlaying()).toBe(false)
  })

  it('rejects when HTMLAudioElement playback fails', async () => {
    const { createAudio, instances } = createAudioFactory()
    const player = createAudioPlayer({ createAudio })
    const completion = player.play('audio://broken')
    await Promise.resolve()

    instances[0].onerror(new Error('decode failed'))

    await expect(completion).rejects.toThrow('Audio playback failed')
    expect(player.isPlaying()).toBe(false)
  })

  it('safely stops and settles active playback', async () => {
    const { createAudio, instances } = createAudioFactory()
    const player = createAudioPlayer({ createAudio })
    const completion = player.play('audio://long')
    await Promise.resolve()

    player.stop()

    await expect(completion).resolves.toEqual({ completed: false })
    expect(instances[0].pause).toHaveBeenCalledOnce()
    expect(instances[0].currentTime).toBe(0)
    expect(player.isPlaying()).toBe(false)
  })

  it('propagates a rejected play promise', async () => {
    const createAudio = () => ({
      play: vi.fn().mockRejectedValue(new Error('autoplay blocked')),
      pause: vi.fn(),
      currentTime: 0,
    })
    const player = createAudioPlayer({ createAudio })

    await expect(player.play('audio://blocked')).rejects.toThrow(
      'autoplay blocked',
    )
    expect(player.isPlaying()).toBe(false)
  })

  it('clears playback state when play throws synchronously', async () => {
    const player = createAudioPlayer({
      createAudio: () => ({
        play() {
          throw new Error('unsupported audio source')
        },
        pause: vi.fn(),
        currentTime: 0,
      }),
    })

    await expect(player.play('invalid://audio')).rejects.toThrow(
      'unsupported audio source',
    )
    expect(player.isPlaying()).toBe(false)
  })
})
