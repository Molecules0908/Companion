import { describe, expect, it, vi } from 'vitest'

import {
  createVoiceSessionController,
  mapVoiceSessionError,
  VoiceSessionStatus,
  VoiceSessionTransitionError,
} from '../src/services/voice/voiceSessionController.js'


function createService() {
  return {
    startListening: vi.fn().mockResolvedValue(undefined),
    stopListening: vi.fn().mockResolvedValue('识别文本'),
  }
}


describe('VoiceSessionController', () => {
  it('runs the explicit recording pipeline and publishes immutable snapshots', async () => {
    const voiceService = createService()
    const controller = createVoiceSessionController({ voiceService })
    const snapshots = []
    const unsubscribe = controller.subscribe((snapshot) => snapshots.push(snapshot))

    expect(controller.getSnapshot()).toEqual({
      status: VoiceSessionStatus.IDLE,
      text: '',
      error: null,
    })
    const starting = controller.startRecording()
    expect(controller.getSnapshot().status).toBe(VoiceSessionStatus.PROCESSING)
    await starting
    expect(controller.getSnapshot().status).toBe(VoiceSessionStatus.RECORDING)
    await controller.stopRecording()

    expect(voiceService.startListening).toHaveBeenCalledOnce()
    expect(voiceService.stopListening).toHaveBeenCalledOnce()
    expect(snapshots.map(({ status }) => status)).toEqual([
      VoiceSessionStatus.PROCESSING,
      VoiceSessionStatus.RECORDING,
      VoiceSessionStatus.PROCESSING,
      VoiceSessionStatus.SUCCESS,
    ])
    expect(controller.getSnapshot()).toEqual({
      status: VoiceSessionStatus.SUCCESS,
      text: '识别文本',
      error: null,
    })
    expect(Object.isFrozen(controller.getSnapshot())).toBe(true)
    unsubscribe()
  })

  it('rejects illegal transitions and duplicate recording starts', async () => {
    const controller = createVoiceSessionController({ voiceService: createService() })
    await expect(controller.stopRecording()).rejects.toBeInstanceOf(
      VoiceSessionTransitionError,
    )
    await controller.startRecording()
    await expect(controller.startRecording()).rejects.toBeInstanceOf(
      VoiceSessionTransitionError,
    )
  })

  it('starts a fresh session after success', async () => {
    const controller = createVoiceSessionController({ voiceService: createService() })
    await controller.startRecording()
    await controller.stopRecording()

    await controller.startRecording()

    expect(controller.getSnapshot()).toEqual({
      status: VoiceSessionStatus.RECORDING,
      text: '',
      error: null,
    })
  })

  it('normalizes permission failures and enters error', async () => {
    const permissionError = new DOMException('Permission denied', 'NotAllowedError')
    const voiceService = createService()
    voiceService.startListening.mockRejectedValue(permissionError)
    const controller = createVoiceSessionController({ voiceService })

    await controller.startRecording()

    expect(controller.getSnapshot()).toEqual({
      status: VoiceSessionStatus.ERROR,
      text: '',
      error: '麦克风权限被拒绝',
    })
  })

  it('handles asynchronous recorder failures while recording', async () => {
    const controller = createVoiceSessionController({ voiceService: createService() })
    await controller.startRecording()

    controller.handleRecordingError(new Error('device lost'))

    expect(controller.getSnapshot()).toEqual({
      status: VoiceSessionStatus.ERROR,
      text: '',
      error: '录音失败，请重试',
    })
  })

  it.each([
    [new Error('Voice Server network request failed'), '语音服务暂时不可用'],
    [new Error('Voice Server request timed out'), '语音服务暂时不可用'],
    [new Error('Voice Server request failed with status 503'), '语音服务暂时不可用'],
    [new Error('Voice Server request failed with status 422'), '录音格式无效，请重试'],
    [new Error('Voice Server request failed with status 413'), '录音格式无效，请重试'],
    [new Error('Voice Server request failed with status 500'), '语音识别失败，请重试'],
    [new Error('Unsupported or invalid audio format'), '录音格式无效，请重试'],
    [new Error('ASR inference failed'), '语音识别失败，请重试'],
  ])('normalizes processing error %s', async (failure, expectedMessage) => {
    const voiceService = createService()
    voiceService.stopListening.mockRejectedValue(failure)
    const controller = createVoiceSessionController({ voiceService })
    await controller.startRecording()

    await controller.stopRecording()

    expect(controller.getSnapshot()).toEqual({
      status: VoiceSessionStatus.ERROR,
      text: '',
      error: expectedMessage,
    })
  })

  it('exposes deterministic error mapping without leaking technical details', () => {
    expect(mapVoiceSessionError(
      new DOMException('denied detail', 'NotAllowedError'),
      'recording',
    )).toBe('麦克风权限被拒绝')
    expect(mapVoiceSessionError(new Error('secret device failure'), 'recording'))
      .toBe('录音失败，请重试')
    expect(mapVoiceSessionError(new Error('secret inference failure'), 'processing'))
      .toBe('语音识别失败，请重试')
  })

  it('unsubscribes and disposes listeners', async () => {
    const controller = createVoiceSessionController({ voiceService: createService() })
    const first = vi.fn()
    const second = vi.fn()
    const unsubscribe = controller.subscribe(first)
    controller.subscribe(second)
    unsubscribe()
    controller.dispose()

    await controller.startRecording()

    expect(first).not.toHaveBeenCalled()
    expect(second).not.toHaveBeenCalled()
  })
})
