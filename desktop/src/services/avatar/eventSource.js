import {
  createAvatarEffectEvent,
  isAvatarEffectEvent,
} from '../../types/avatarEffectEvent.js'


export function createAvatarEventSource({ controller }) {
  const emit = (event) => {
    if (!isAvatarEffectEvent(event)) {
      throw new Error('AvatarEventSource requires an AvatarEffectEvent')
    }
    controller.dispatch(event)
    return event
  }

  return Object.freeze({
    emit,
    emitType(type, payload = {}) {
      return emit(createAvatarEffectEvent({ type, payload }))
    },
  })
}
