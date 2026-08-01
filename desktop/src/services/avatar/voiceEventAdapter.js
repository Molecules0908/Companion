import { createAvatarEffectEvent } from '../../types/avatarEffectEvent.js'


export function createVoiceEventAdapter({ eventSource }) {
  const emit = (type) => {
    const event = createAvatarEffectEvent({ type })
    eventSource.emit(event)
    return event
  }

  return Object.freeze({
    onVoiceInputStarted: () => emit('voice_input_started'),
    onVoiceInputFinished: () => emit('voice_input_finished'),
    onSpeechStarted: () => emit('speech_started'),
    onSpeechFinished: () => emit('speech_finished'),
  })
}
