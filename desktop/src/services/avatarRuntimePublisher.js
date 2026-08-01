const RUNTIME_PUBLISH_EVENT = 'companion:publish-avatar-runtime'

export function publishAvatarRuntimeSnapshot(snapshot, target = window) {
  target.dispatchEvent(new CustomEvent(RUNTIME_PUBLISH_EVENT, {
    detail: JSON.stringify(snapshot),
  }))
}
