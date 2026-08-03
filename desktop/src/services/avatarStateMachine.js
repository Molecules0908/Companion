const DEFAULT_STATE = Object.freeze({
  status: 'idle', expression: 'neutral', action: 'none',
})
const THINKING_STATE = Object.freeze({
  status: 'thinking', expression: 'thinking', action: 'none',
})
const LISTENING_STATE = Object.freeze({
  status: 'listening', expression: 'neutral', action: 'none',
})
const SPEAKING_STATE = Object.freeze({
  status: 'speaking', expression: 'neutral', action: 'none',
})
const HAPPY_STATE = Object.freeze({
  status: 'idle', expression: 'happy', action: 'wave',
})
const CONCERNED_STATE = Object.freeze({
  status: 'idle', expression: 'concerned', action: 'none',
})

const SUPPORTED_EMOTIONS = new Set([
  'neutral', 'happy', 'comfort', 'concerned', 'excited',
])

const EMOTION_EXPRESSIONS = Object.freeze({
  happy: 'happy',
  excited: 'happy',
  comfort: 'concerned',
  concerned: 'concerned',
})

const snapshot = (state) => Object.freeze({
  status: state.status,
  expression: state.expression,
  action: state.action,
})

export function createAvatarStateMachine({
  initialState = DEFAULT_STATE,
  onStateChange = () => {},
  setTimer = (callback, delay) => globalThis.setTimeout(callback, delay),
  clearTimer = (timerId) => globalThis.clearTimeout(timerId),
  happyDuration = 800,
  concernedDuration = 1500,
  emotionDuration = 800,
} = {}) {
  let backendState = snapshot(initialState)
  let temporaryState = null
  let currentEmotion = 'neutral'
  let emotionActive = false
  let lifecycleTimerId = null
  let emotionTimerId = null
  let displayedState = backendState

  const clearLifecycleTimer = () => {
    if (lifecycleTimerId !== null) {
      clearTimer(lifecycleTimerId)
      lifecycleTimerId = null
    }
  }

  const clearEmotionTimer = () => {
    if (emotionTimerId !== null) {
      clearTimer(emotionTimerId)
      emotionTimerId = null
    }
  }

  const composeState = () => {
    const lifecycleState = temporaryState ?? backendState ?? DEFAULT_STATE
    const lifecycleOwnsExpression = (
      temporaryState !== null
      && temporaryState.status !== 'speaking'
    )
    const expression = emotionActive && !lifecycleOwnsExpression
      ? (EMOTION_EXPRESSIONS[currentEmotion] ?? 'neutral')
      : lifecycleState.expression
    return snapshot({
      ...lifecycleState,
      expression,
    })
  }

  const notify = () => {
    displayedState = composeState()
    onStateChange(displayedState, currentEmotion)
  }

  const restoreBackendState = () => {
    clearLifecycleTimer()
    temporaryState = null
    notify()
  }

  const clearEmotion = () => {
    clearEmotionTimer()
    currentEmotion = 'neutral'
    emotionActive = false
    notify()
  }

  const enterTemporaryState = (state, duration = null) => {
    clearLifecycleTimer()
    temporaryState = snapshot(state)
    notify()
    if (duration !== null) {
      lifecycleTimerId = setTimer(restoreBackendState, duration)
    }
  }

  return Object.freeze({
    getState: () => displayedState,
    getEmotion: () => currentEmotion,
    enterIdle: () => enterTemporaryState(DEFAULT_STATE),
    enterListening: () => enterTemporaryState(LISTENING_STATE),
    enterThinking: () => enterTemporaryState(THINKING_STATE),
    enterSpeaking: () => enterTemporaryState(SPEAKING_STATE),
    enterHappy: () => enterTemporaryState(HAPPY_STATE, happyDuration),
    enterConcerned: () => enterTemporaryState(
      CONCERNED_STATE,
      concernedDuration,
    ),
    setEmotion(emotion) {
      if (!SUPPORTED_EMOTIONS.has(emotion)) {
        throw new Error(`Unsupported avatar emotion: ${emotion}`)
      }
      clearEmotionTimer()
      currentEmotion = emotion
      emotionActive = true
      notify()
    },
    clearEmotion,
    finishReply() {
      clearLifecycleTimer()
      temporaryState = null
      notify()
      clearEmotionTimer()
      emotionTimerId = setTimer(clearEmotion, emotionDuration)
    },
    setBackendState(state) {
      backendState = snapshot(state)
      notify()
    },
    restoreBackendState,
    dispose() {
      clearLifecycleTimer()
      clearEmotionTimer()
    },
  })
}
