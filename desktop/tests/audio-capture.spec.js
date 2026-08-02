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
  it('prefers the webm Opus recording format when supported', async () => {
    const stream = { getTracks: () => [{ stop: vi.fn() }] }
    const constructorCalls = []
    class FormatAwareRecorder {
      static isTypeSupported = vi.fn((type) => (
        type === 'audio/webm;codecs=opus' || type === 'audio/webm'
      ))

      constructor(receivedStream, options) {
        constructorCalls.push([receivedStream, options])
        this.state = 'inactive'
        this.mimeType = options.mimeType
        this.listeners = new Map()
      }

      addEventListener(event, callback) { this.listeners.set(event, callback) }
      start() { this.state = 'recording' }
      stop() { this.state = 'inactive'; this.listeners.get('stop')?.() }
    }
    const capture = createAudioCapture({
      getUserMedia: vi.fn().mockResolvedValue(stream),
      MediaRecorderClass: FormatAwareRecorder,
    })

    await capture.startRecording()

    expect(constructorCalls).toEqual([
      [stream, { mimeType: 'audio/webm;codecs=opus' }],
    ])
  })

  it('uses the browser default when no preferred format is supported', async () => {
    const constructorCalls = []
    class DefaultFormatRecorder {
      static isTypeSupported = vi.fn().mockReturnValue(false)

      constructor(...args) {
        constructorCalls.push(args)
        this.state = 'inactive'
        this.mimeType = 'audio/mp4'
        this.listeners = new Map()
      }

      addEventListener(event, callback) { this.listeners.set(event, callback) }
      start() { this.state = 'recording' }
      stop() { this.state = 'inactive'; this.listeners.get('stop')?.() }
    }
    const stream = { getTracks: () => [{ stop: vi.fn() }] }
    const capture = createAudioCapture({
      getUserMedia: vi.fn().mockResolvedValue(stream),
      MediaRecorderClass: DefaultFormatRecorder,
    })

    await capture.startRecording()

    expect(constructorCalls).toEqual([[stream]])
  })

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

  it('rejects a concurrent start while microphone permission is pending', async () => {
    let resolvePermission
    const getUserMedia = vi.fn(() => new Promise((resolve) => {
      resolvePermission = resolve
    }))
    const { FakeMediaRecorder } = createMediaRecorderFactory()
    const capture = createAudioCapture({ getUserMedia, MediaRecorderClass: FakeMediaRecorder })

    const firstStart = capture.startRecording()
    await expect(capture.startRecording()).rejects.toThrow(
      'Audio recording is already starting',
    )
    resolvePermission({ getTracks: () => [{ stop: vi.fn() }] })
    await firstStart

    expect(getUserMedia).toHaveBeenCalledOnce()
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
    const onRecordingError = vi.fn()
    const capture = createAudioCapture({
      getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [track] }),
      MediaRecorderClass: FakeMediaRecorder,
      onRecordingError,
    })
    await capture.startRecording()

    const deviceError = new Error('device lost')
    instances[0].listeners.get('error')?.({ error: deviceError })

    expect(capture.isRecording()).toBe(false)
    expect(track.stop).toHaveBeenCalledOnce()
    expect(onRecordingError).toHaveBeenCalledWith(deviceError)
    await expect(capture.stopRecording()).rejects.toBe(deviceError)
  })

  it('cleans up when MediaRecorder.stop throws synchronously', async () => {
    const track = { stop: vi.fn() }
    class StopFailingRecorder {
      constructor() {
        this.state = 'inactive'
        this.mimeType = 'audio/webm'
        this.listeners = new Map()
      }
      addEventListener(event, callback) { this.listeners.set(event, callback) }
      start() { this.state = 'recording' }
      stop() { throw new Error('stop failed') }
    }
    const capture = createAudioCapture({
      getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [track] }),
      MediaRecorderClass: StopFailingRecorder,
    })
    await capture.startRecording()

    await expect(capture.stopRecording()).rejects.toThrow('stop failed')
    expect(track.stop).toHaveBeenCalledOnce()
    expect(capture.isRecording()).toBe(false)
  })

  it('rejects a pending stop when disposed', async () => {
    const track = { stop: vi.fn() }
    class DeferredStopRecorder {
      constructor() {
        this.state = 'inactive'
        this.mimeType = 'audio/webm'
        this.listeners = new Map()
      }
      addEventListener(event, callback) { this.listeners.set(event, callback) }
      start() { this.state = 'recording' }
      stop() { this.state = 'inactive' }
    }
    const capture = createAudioCapture({
      getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [track] }),
      MediaRecorderClass: DeferredStopRecorder,
    })
    await capture.startRecording()
    const stopping = capture.stopRecording()

    capture.dispose()

    await expect(stopping).rejects.toThrow('Audio capture is disposed')
    expect(track.stop).toHaveBeenCalledOnce()
  })
})
