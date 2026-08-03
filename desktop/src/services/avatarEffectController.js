import { createAvatarActionQueue } from './avatarActionQueue.js'
import { createAvatarStateMachine } from './avatarStateMachine.js'
import { mapEmotion } from './emotionMapper.js'

const SUPPORTED_ACTIONS = new Set(['wave', 'nod'])

export function createAvatarEffectController(options = {}) {
  const {
    onStateChange = () => {},
    onActionChange = () => {},
    runtimeStore = null,
    emotionMapper = mapEmotion,
  } = options
  const initialSnapshot = runtimeStore?.getSnapshot()
  let currentState = {
    status: initialSnapshot?.status ?? 'idle',
    expression: initialSnapshot?.expression ?? 'neutral',
    action: initialSnapshot?.action ?? 'none',
  }
  let currentEmotion = initialSnapshot?.emotion ?? 'neutral'
  let currentAction = initialSnapshot?.action ?? 'none'

  const publishSnapshot = () => runtimeStore?.update({
    status: currentState.status,
    expression: currentState.expression,
    emotion: currentEmotion,
    action: currentAction === 'none' ? currentState.action : currentAction,
  })

  const handleStateChange = (state, emotion) => {
    currentState = state
    currentEmotion = emotion
    publishSnapshot()
    onStateChange(state, emotion)
  }
  const handleActionChange = (action) => {
    currentAction = action
    publishSnapshot()
    onActionChange(action)
  }

  const stateMachine = options.stateMachine ?? createAvatarStateMachine({
    onStateChange: handleStateChange,
  })
  const actionQueue = options.actionQueue ?? createAvatarActionQueue({
    onActionChange: handleActionChange,
  })

  const dispatch = (event) => {
    switch (event?.type) {
      case 'message_sent':
        stateMachine.enterThinking()
        break
      case 'assistant_reply':
        stateMachine.setEmotion(emotionMapper(event.payload.text))
        stateMachine.enterSpeaking()
        break
      case 'chat_finished':
        stateMachine.finishReply()
        break
      case 'request_failed':
        stateMachine.clearEmotion()
        stateMachine.enterConcerned()
        break
      case 'idle_enter':
        stateMachine.enterIdle()
        break
      case 'idle_exit':
        stateMachine.restoreBackendState()
        break
      case 'action_trigger':
        actionQueue.enqueue(event.payload.action)
        break
      case 'backend_state_updated': {
        const { status, expression, action } = event.payload
        if (SUPPORTED_ACTIONS.has(action)) {
          actionQueue.enqueue(action)
        }
        stateMachine.setBackendState({
          status,
          expression,
          action: 'none',
        })
        break
      }
      case 'voice_input_started':
        stateMachine.enterListening()
        break
      case 'voice_input_finished':
        stateMachine.restoreBackendState()
        break
      case 'speech_started':
        stateMachine.enterSpeaking()
        break
      case 'speech_finished':
        stateMachine.restoreBackendState()
        break
      default:
        throw new Error(`Unsupported avatar effect event: ${event?.type}`)
    }
  }

  return Object.freeze({
    dispatch,
    dispose() {
      stateMachine.dispose()
      actionQueue.dispose()
    },
  })
}
