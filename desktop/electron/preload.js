const { contextBridge, ipcRenderer } = require('electron')


const SHOW_MESSAGE_CHANNEL = 'show-message'
const SEND_CHAT_CHANNEL = 'send-chat'
const UPDATE_AVATAR_CHANNEL = 'update-avatar'
const RESET_SESSION_CHANNEL = 'reset-session'
const HIDE_WINDOW_CHANNEL = 'hide-window'
const SHOW_WINDOW_CHANNEL = 'show-window'
const QUIT_APP_CHANNEL = 'quit-app'
const SET_WINDOW_MODE_CHANNEL = 'set-window-mode'
const GET_WINDOW_STATE_CHANNEL = 'get-window-state'
const GET_AVATAR_RUNTIME_CHANNEL = 'get-avatar-runtime'
const AVATAR_RUNTIME_UPDATED_CHANNEL = 'avatar-runtime-updated'
const PUBLISH_AVATAR_RUNTIME_CHANNEL = 'publish-avatar-runtime'
const RUNTIME_PUBLISH_EVENT = 'companion:publish-avatar-runtime'
const VOICE_TRANSCRIBE_CHANNEL = 'voice:transcribe'
const VOICE_SYNTHESIZE_CHANNEL = 'voice:synthesize'
const GET_VOICE_STATUS_CHANNEL = 'get-voice-status'
const VOICE_STATUS_UPDATED_CHANNEL = 'voice-status-updated'
const GET_VOICE_DIAGNOSTICS_CHANNEL = 'get-voice-diagnostics'
const VOICE_DIAGNOSTICS_UPDATED_CHANNEL = 'voice-diagnostics-updated'

function subscribe(channel, callback) {
  const listener = (_event, ...args) => callback(...args)
  ipcRenderer.on(channel, listener)

  return () => {
    ipcRenderer.removeListener(channel, listener)
  }
}

function freezeDiagnostics(snapshot) {
  return Object.freeze({ ...snapshot })
}

async function transcribeAudio(audio) {
  if (typeof audio?.arrayBuffer !== 'function') {
    throw new TypeError('Voice transcription requires an audio Blob')
  }
  if (typeof audio.type !== 'string' || !audio.type.startsWith('audio/')) {
    throw new TypeError('Voice transcription requires an audio content type')
  }
  const bytes = new Uint8Array(await audio.arrayBuffer())
  return ipcRenderer.invoke(VOICE_TRANSCRIBE_CHANNEL, {
    bytes,
    contentType: audio.type,
    filename: 'recording.webm',
  })
}

window.addEventListener(RUNTIME_PUBLISH_EVENT, (event) => {
  try {
    const snapshot = typeof event.detail === 'string'
      ? JSON.parse(event.detail)
      : event.detail
    ipcRenderer.send(PUBLISH_AVATAR_RUNTIME_CHANNEL, snapshot)
  } catch {
    // Malformed internal signals never cross the process boundary.
  }
})

const companionApi = Object.freeze({
  showMessage(callback) {
    return subscribe(SHOW_MESSAGE_CHANNEL, callback)
  },
  sendChat(message) {
    return ipcRenderer.invoke(SEND_CHAT_CHANNEL, message)
  },
  onAvatarUpdate(callback) {
    return subscribe(UPDATE_AVATAR_CHANNEL, callback)
  },
  resetSession() {
    return ipcRenderer.invoke(RESET_SESSION_CHANNEL)
  },
  hideWindow() {
    return ipcRenderer.invoke(HIDE_WINDOW_CHANNEL)
  },
  showWindow() {
    return ipcRenderer.invoke(SHOW_WINDOW_CHANNEL)
  },
  quitApp() {
    return ipcRenderer.invoke(QUIT_APP_CHANNEL)
  },
  setWindowMode(mode) {
    return ipcRenderer.invoke(SET_WINDOW_MODE_CHANNEL, mode)
  },
  getWindowState() {
    return ipcRenderer.invoke(GET_WINDOW_STATE_CHANNEL)
  },
  getAvatarRuntime() {
    return ipcRenderer.invoke(GET_AVATAR_RUNTIME_CHANNEL)
  },
  onAvatarRuntimeUpdate(callback) {
    return subscribe(AVATAR_RUNTIME_UPDATED_CHANNEL, callback)
  },
  voice: Object.freeze({
    transcribe: transcribeAudio,
    synthesize(text, voiceContext) {
      return voiceContext === undefined
        ? ipcRenderer.invoke(VOICE_SYNTHESIZE_CHANNEL, text)
        : ipcRenderer.invoke(VOICE_SYNTHESIZE_CHANNEL, { text, voiceContext })
    },
    getStatus() {
      return ipcRenderer.invoke(GET_VOICE_STATUS_CHANNEL)
    },
    onStatusUpdate(callback) {
      return subscribe(VOICE_STATUS_UPDATED_CHANNEL, callback)
    },
    async getDiagnostics() {
      return freezeDiagnostics(
        await ipcRenderer.invoke(GET_VOICE_DIAGNOSTICS_CHANNEL),
      )
    },
    onDiagnosticsUpdate(callback) {
      return subscribe(VOICE_DIAGNOSTICS_UPDATED_CHANNEL, (snapshot) => {
        callback(freezeDiagnostics(snapshot))
      })
    },
  }),
})

const voiceApi = Object.freeze({
  transcribe: transcribeAudio,
})

contextBridge.exposeInMainWorld('companion', companionApi)
contextBridge.exposeInMainWorld('voice', voiceApi)
