export const VoiceSessionStatus = Object.freeze({
  IDLE: 'idle',
  RECORDING: 'recording',
  PROCESSING: 'processing',
  SUCCESS: 'success',
  ERROR: 'error',
})


const ALLOWED_TRANSITIONS = Object.freeze({
  [VoiceSessionStatus.IDLE]: Object.freeze([VoiceSessionStatus.PROCESSING]),
  [VoiceSessionStatus.RECORDING]: Object.freeze([
    VoiceSessionStatus.PROCESSING,
    VoiceSessionStatus.ERROR,
  ]),
  [VoiceSessionStatus.PROCESSING]: Object.freeze([
    VoiceSessionStatus.RECORDING,
    VoiceSessionStatus.SUCCESS,
    VoiceSessionStatus.ERROR,
  ]),
  [VoiceSessionStatus.SUCCESS]: Object.freeze([VoiceSessionStatus.IDLE]),
  [VoiceSessionStatus.ERROR]: Object.freeze([VoiceSessionStatus.IDLE]),
})


export class VoiceSessionTransitionError extends Error {
  constructor(from, to) {
    super(`Invalid Voice session transition: ${from} → ${to}`)
    this.name = 'VoiceSessionTransitionError'
  }
}


function createSnapshot({ status, text = '', error = null }) {
  return Object.freeze({ status, text, error })
}


export function mapVoiceSessionError(error, phase) {
  const name = typeof error?.name === 'string' ? error.name : ''
  const message = error instanceof Error ? error.message : String(error)
  if (name === 'NotAllowedError' || name === 'SecurityError') {
    return '麦克风权限被拒绝'
  }
  if (name === 'NotFoundError') {
    return '未找到可用的麦克风'
  }
  if (/status (413|422)|unsupported|invalid audio|audio format|audio content type|empty audio/i.test(message)) {
    return '录音格式无效，请重试'
  }
  if (/network|timed out|unavailable|offline|status 503/i.test(message)) {
    return '语音服务暂时不可用'
  }
  return phase === VoiceSessionStatus.RECORDING
    ? '录音失败，请重试'
    : '语音识别失败，请重试'
}


export function createVoiceSessionController({ voiceService }) {
  let snapshot = createSnapshot({ status: VoiceSessionStatus.IDLE })
  const subscribers = new Set()

  const publish = () => {
    for (const subscriber of subscribers) subscriber(snapshot)
  }

  const transition = (status, changes = {}) => {
    if (!ALLOWED_TRANSITIONS[snapshot.status].includes(status)) {
      throw new VoiceSessionTransitionError(snapshot.status, status)
    }
    snapshot = createSnapshot({
      status,
      text: changes.text ?? '',
      error: changes.error ?? null,
    })
    publish()
    return snapshot
  }

  const resetCompletedSession = () => {
    if (
      snapshot.status === VoiceSessionStatus.SUCCESS
      || snapshot.status === VoiceSessionStatus.ERROR
    ) {
      transition(VoiceSessionStatus.IDLE)
    }
  }

  return Object.freeze({
    getSnapshot() {
      return snapshot
    },
    subscribe(callback) {
      subscribers.add(callback)
      return () => subscribers.delete(callback)
    },
    async startRecording() {
      resetCompletedSession()
      if (snapshot.status !== VoiceSessionStatus.IDLE) {
        throw new VoiceSessionTransitionError(
          snapshot.status,
          VoiceSessionStatus.PROCESSING,
        )
      }
      transition(VoiceSessionStatus.PROCESSING)
      try {
        await voiceService.startListening()
        transition(VoiceSessionStatus.RECORDING)
      } catch (error) {
        transition(VoiceSessionStatus.ERROR, {
          error: mapVoiceSessionError(error, VoiceSessionStatus.RECORDING),
        })
      }
      return snapshot
    },
    async stopRecording() {
      if (snapshot.status !== VoiceSessionStatus.RECORDING) {
        throw new VoiceSessionTransitionError(
          snapshot.status,
          VoiceSessionStatus.PROCESSING,
        )
      }
      transition(VoiceSessionStatus.PROCESSING)
      try {
        const text = await voiceService.stopListening()
        transition(VoiceSessionStatus.SUCCESS, { text })
      } catch (error) {
        transition(VoiceSessionStatus.ERROR, {
          error: mapVoiceSessionError(error, VoiceSessionStatus.PROCESSING),
        })
      }
      return snapshot
    },
    handleRecordingError(error) {
      if (snapshot.status !== VoiceSessionStatus.RECORDING) return snapshot
      return transition(VoiceSessionStatus.ERROR, {
        error: mapVoiceSessionError(error, VoiceSessionStatus.RECORDING),
      })
    },
    reset() {
      resetCompletedSession()
      return snapshot
    },
    dispose() {
      subscribers.clear()
    },
  })
}
