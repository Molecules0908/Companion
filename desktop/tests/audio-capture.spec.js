import { describe, expect, it, vi } from 'vitest'

import { createAudioCapture } from '../src/services/voice/audioCapture.js'


function createMediaRecorderFactory() {
  const instances = []
  class FakeMediaRecorder {
    constructor(stream) {
      this.stream = stream
      this.state = 'inactive'
      this.mimeType = 'audio/webm'
      this.listeners = new Map()
      instances.push(this)
    }

    addEventListener(event, callback) {
      this.listeners.set(event, callback)
    }

    start() {
      this.state = 'recording'
    }

    stop() {
      this.state = 'inactive'
      this.listeners.get('dataavailable')?.({
        data: new Blob(['voice'], { type: this.mimeType }),
      })
      this.listeners.get('stop')?.()
    }
  }
  return { FakeMediaRecorder, instances }
}

describe('AudioCapture', () => {
  it('requests microphone permission and starts recording', async () => {
    const track = { stop: vi.fn() }
    const stream = { getTracks: () => [track] }
    const getUserMedia = vi.fn().mockResolvedValue(stream)
    const { FakeMediaRecorder } = createMediaRecorderFactory()
    const capture = createAudioCapture({
      getUserMedia,
      MediaRecorderClass: FakeMediaRecorder,
    })

    await expect(capture.requestPermission()).resolves.toBe(stream)
    await capture.startRecording()

    expect(getUserMedia).toHaveBeenCalledWith({ audio: true })
    expect(capture.isRecording()).toBe(true)
  })

  it('returns an audio Blob and releases every stream track on stop', async () => {
    const track = { stop: vi.fn() }
    const { FakeMediaRecorder } = createMediaRecorderFactory()
    const capture = createAudioCapture({
      getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [track] }),
      MediaRecorderClass: FakeMediaRecorder,
    })
    await capture.startRecording()

    const audio = await capture.stopRecording()

    expect(audio).toBeInstanceOf(Blob)
    expect(audio.type).toBe('audio/webm')
    expect(audio.size).toBeGreaterThan(0)
    expect(track.stop).toHaveBeenCalledOnce()
    expect(capture.isRecording()).toBe(false)
  })

  it('propagates microphone permission failures', async () => {
    const permissionError = new Error('Permission denied')
    const capture = createAudioCapture({
      getUserMedia: vi.fn().mockRejectedValue(permissionError),
      MediaRecorderClass: class {},
    })

    await expect(capture.startRecording()).rejects.toBe(permissionError)
    expect(capture.isRecording()).toBe(false)
  })

  it('releases an acquired stream when disposed', async () => {
    const track = { stop: vi.fn() }
    const capture = createAudioCapture({
      getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [track] }),
      MediaRecorderClass: class {},
    })
    await capture.requestPermission()

    capture.dispose()

    expect(track.stop).toHaveBeenCalledOnce()
  })

  it('releases a stream that arrives after disposal and does not record', async () => {
    let resolvePermission
    const track = { stop: vi.fn() }
    const getUserMedia = vi.fn(() => new Promise((resolve) => {
      resolvePermission = resolve
    }))
    const { FakeMediaRecorder, instances } = createMediaRecorderFactory()
    const capture = createAudioCapture({ getUserMedia, MediaRecorderClass: FakeMediaRecorder })

    const starting = capture.startRecording()
    capture.dispose()
    resolvePermission({ getTracks: () => [track] })

    await expect(starting).rejects.toThrow('Audio capture is disposed')
    expect(track.stop).toHaveBeenCalledOnce()
    expect(instances).toHaveLength(0)
  })

  it('releases the stream when the recorder fails while active', async () => {
    const track = { stop: vi.fn() }
    const { FakeMediaRecorder, instances } = createMediaRecorderFactory()
    const capture = createAudioCapture({
      getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [track] }),
      MediaRecorderClass: FakeMediaRecorder,
    })
    await capture.startRecording()

    instances[0].listeners.get('error')?.({ error: new Error('device lost') })

    expect(capture.isRecording()).toBe(false)
    expect(track.stop).toHaveBeenCalledOnce()
    await expect(capture.stopRecording()).rejects.toThrow(
      'Audio recording is not active',
    )
  })
})
