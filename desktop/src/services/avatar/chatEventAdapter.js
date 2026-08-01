import { createAvatarEffectEvent } from '../../types/avatarEffectEvent.js'


export function createChatEventAdapter({ eventSource }) {
  const emit = (type, payload = {}) => {
    const event = createAvatarEffectEvent({ type, payload })
    eventSource.emit(event)
    return event
  }

  return Object.freeze({
    onMessageSent: () => emit('message_sent'),
    onAssistantReply(text) {
      if (typeof text !== 'string' || text.trim() === '') {
        throw new Error('Assistant reply text must not be empty')
      }
      return emit('assistant_reply', { text })
    },
    onChatFinished: () => emit('chat_finished'),
    onRequestFailed(error) {
      if (!(error instanceof Error)) {
        throw new Error('Request failure must be an Error')
      }
      return emit('request_failed', { message: error.message })
    },
  })
}
