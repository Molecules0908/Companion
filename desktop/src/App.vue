<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'

import ChatBubble from './components/ChatBubble.vue'
import ChatHistory from './components/ChatHistory.vue'
import ChatInput from './components/ChatInput.vue'
import CompanionAvatar from './components/CompanionAvatar.vue'
import CompanionLayout from './components/CompanionLayout.vue'
import VoiceButton from './components/VoiceButton.vue'
import VoiceDiagnostics from './components/VoiceDiagnostics.vue'
import VoiceSessionStatus from './components/VoiceSessionStatus.vue'
import { calculateDisplayTime } from './utils/chatBubble.js'
import {
  createIdleManager,
  PresenceState,
} from './services/idleManager.js'
import { createAvatarEffectController } from './services/avatarEffectController.js'
import { createAvatarRuntimeStore } from './services/avatarRuntimeStore.js'
import { publishAvatarRuntimeSnapshot } from './services/avatarRuntimePublisher.js'
import { createAvatarEventSource } from './services/avatar/eventSource.js'
import { createChatEventAdapter } from './services/avatar/chatEventAdapter.js'
import { createVoiceEventAdapter } from './services/avatar/voiceEventAdapter.js'
import { createHttpASRAdapter } from './services/voice/httpASRAdapter.js'
import { createHttpTTSAdapter } from './services/voice/httpTTSAdapter.js'
import { createVoiceService } from './services/voice/voiceService.js'
import {
  createVoiceSessionController,
  VoiceSessionStatus as VoiceStatus,
} from './services/voice/voiceSessionController.js'
import { playVoiceReply } from './services/voice/voicePlayback.js'
import { createAudioCapture } from './services/voice/audioCapture.js'
import { createAudioPlayer } from './services/voice/audioPlayer.js'
import { createMessage, MessageRole } from './types/message.js'


const runtimeStore = createAvatarRuntimeStore({
  publishSnapshot: publishAvatarRuntimeSnapshot,
})
const runtimeSnapshot = ref(runtimeStore.getSnapshot())
const unsubscribeRuntime = runtimeStore.subscribe((snapshot) => {
  runtimeSnapshot.value = snapshot
})
const avatarState = computed(() => ({
  status: runtimeSnapshot.value.status,
  expression: runtimeSnapshot.value.expression,
  action: runtimeSnapshot.value.action,
}))
const avatarEmotion = computed(() => runtimeSnapshot.value.emotion)
const avatarEffectController = createAvatarEffectController({
  runtimeStore,
})

const avatarEventSource = createAvatarEventSource({
  controller: avatarEffectController,
})
const chatEventAdapter = createChatEventAdapter({
  eventSource: avatarEventSource,
})
const voiceEventAdapter = createVoiceEventAdapter({
  eventSource: avatarEventSource,
})
let voiceSessionController = null
const voiceService = createVoiceService({
  asrAdapter: createHttpASRAdapter(),
  ttsAdapter: createHttpTTSAdapter(),
  audioCapture: createAudioCapture({
    onRecordingError(error) {
      voiceEventAdapter.onVoiceInputFinished()
      voiceSessionController?.handleRecordingError(error)
    },
  }),
  audioPlayer: createAudioPlayer(),
})

const chatBubble = reactive({
  visible: false,
  text: '',
})
const inputMessage = ref('')
const requestState = ref('idle')
const messages = ref([])
const mode = ref('companion')
const voiceSession = ref(Object.freeze({
  status: VoiceStatus.IDLE,
  text: '',
  error: null,
}))
let pendingVoiceInput = false
voiceSessionController = createVoiceSessionController({ voiceService })
const unsubscribeVoiceSession = voiceSessionController.subscribe((snapshot) => {
  voiceSession.value = snapshot
  if (snapshot.status === VoiceStatus.SUCCESS) {
    inputMessage.value = snapshot.text
    pendingVoiceInput = true
  }
})
const voiceButtonState = computed(() => {
  if (voiceSession.value.status === VoiceStatus.RECORDING) return 'recording'
  if (voiceSession.value.status === VoiceStatus.PROCESSING) return 'processing'
  return 'idle'
})
const voiceServerStatus = ref('offline')
const voiceOutputError = ref('')
const voiceDiagnostics = ref(Object.freeze({
  status: 'offline',
  pid: null,
  uptime: 0,
  version: '0.64',
  lastHealthCheck: null,
  restartCount: 0,
  lastError: null,
}))

const bubbleMessage = computed(
  () => (chatBubble.visible ? chatBubble.text : ''),
)

let hideTimer = null
let bubbleCompletesReply = false
let unsubscribeCompanion = null
let unsubscribeAvatar = null
let unsubscribeVoiceStatus = null
let unsubscribeVoiceDiagnostics = null
let activeVoiceRequest = null

const updateInputMessage = (value) => {
  inputMessage.value = value
  pendingVoiceInput = false
}

const clearHideTimer = () => {
  if (hideTimer !== null) {
    window.clearTimeout(hideTimer)
    hideTimer = null
  }
}

const idleManager = createIdleManager({
  onStateChange(state) {
    if (
      state === PresenceState.IDLE
      && requestState.value !== 'sending'
    ) {
      avatarEventSource.emitType('idle_enter')
    } else if (requestState.value !== 'sending') {
      avatarEventSource.emitType('idle_exit')
    }
  },
})

const hideMessage = () => {
  const shouldCelebrate = bubbleCompletesReply
  clearHideTimer()
  chatBubble.visible = false
  chatBubble.text = ''
  bubbleCompletesReply = false
  if (shouldCelebrate) {
    chatEventAdapter.onChatFinished()
  }
}

const showMessage = (text, { completeReply = false } = {}) => {
  clearHideTimer()

  chatBubble.visible = true
  chatBubble.text = text
  bubbleCompletesReply = completeReply
  hideTimer = window.setTimeout(
    hideMessage,
    calculateDisplayTime(text),
  )
}

const appendMessage = (role, content) => {
  messages.value = [
    ...messages.value,
    createMessage({ role, content }),
  ]
}

const speakAssistantReply = async (text, voiceContext) => {
  voiceOutputError.value = ''
  await playVoiceReply({
    text,
    voiceContext,
    voiceService,
    voiceEventAdapter,
    onError() {
      voiceOutputError.value = '语音输出失败'
    },
  })
}

const handleAssistantMessage = (text, voiceContext) => {
  const shouldSpeak = activeVoiceRequest !== null
  activeVoiceRequest = null
  appendMessage(MessageRole.ASSISTANT, text)
  chatEventAdapter.onAssistantReply(text)
  showMessage(text, { completeReply: true })
  if (shouldSpeak) {
    void speakAssistantReply(text, voiceContext)
  }
}

const applyBackendAvatarState = (state) => {
  avatarEventSource.emitType('backend_state_updated', state)
}

const sendInputMessage = async (message) => {
  if (requestState.value === 'sending') {
    return false
  }

  appendMessage(MessageRole.USER, message)
  activeVoiceRequest = pendingVoiceInput ? Symbol('voice-request') : null
  pendingVoiceInput = false
  requestState.value = 'sending'
  inputMessage.value = ''
  idleManager.recordActivity()
  chatEventAdapter.onMessageSent()

  try {
    if (typeof window.companion?.sendChat !== 'function') {
      throw new Error('Desktop chat bridge is not configured')
    }
    const result = await window.companion.sendChat(message)
    requestState.value = result?.ok === false ? 'error' : 'success'
    if (
      result?.avatar_state !== undefined
      && typeof window.companion?.onAvatarUpdate !== 'function'
    ) {
      applyBackendAvatarState(result.avatar_state)
    }
    if (result?.ok === false) {
      activeVoiceRequest = null
      bubbleCompletesReply = false
      chatEventAdapter.onRequestFailed(new Error('Backend request failed'))
    } else if (!chatBubble.visible) {
      avatarEventSource.emitType('idle_exit')
    }
    return result?.ok !== false
  } catch (error) {
    activeVoiceRequest = null
    requestState.value = 'error'
    bubbleCompletesReply = false
    const requestError = error instanceof Error
      ? error
      : new Error(String(error))
    chatEventAdapter.onRequestFailed(requestError)
    showMessage('连接失败')
    return false
  } finally {
    requestState.value = 'idle'
  }
}

const startVoiceInput = async () => {
  if (
    requestState.value === 'sending'
    || voiceSession.value.status === VoiceStatus.PROCESSING
  ) {
    return
  }

  if (voiceSession.value.status === VoiceStatus.RECORDING) {
    voiceEventAdapter.onVoiceInputFinished()
    await voiceSessionController.stopRecording()
    return
  }

  voiceEventAdapter.onVoiceInputStarted()
  await voiceSessionController.startRecording()
  if (voiceSession.value.status === VoiceStatus.ERROR) {
    voiceEventAdapter.onVoiceInputFinished()
  }
}

const resetConversation = async () => {
  try {
    if (typeof window.companion?.resetSession !== 'function') {
      throw new Error('Desktop session bridge is not configured')
    }
    await window.companion.resetSession()
    messages.value = []
  } catch {
    showMessage('连接失败')
  }
}

const changeMode = async (nextMode) => {
  try {
    if (typeof window.companion?.setWindowMode !== 'function') {
      throw new Error('Desktop window mode bridge is not configured')
    }
    await window.companion.setWindowMode(nextMode)
    mode.value = nextMode
  } catch {
    showMessage('操作失败')
  }
}

const hideDesktopWindow = async () => {
  try {
    if (typeof window.companion?.hideWindow !== 'function') {
      throw new Error('Desktop window bridge is not configured')
    }
    await window.companion.hideWindow()
  } catch {
    showMessage('操作失败')
  }
}

const recordActivity = () => {
  idleManager.recordActivity()
}

onMounted(async () => {
  idleManager.start()
  window.addEventListener('pointerdown', recordActivity)
  window.addEventListener('keydown', recordActivity)

  if (typeof window.companion?.showMessage === 'function') {
    const unsubscribe = window.companion.showMessage(handleAssistantMessage)
    if (typeof unsubscribe === 'function') {
      unsubscribeCompanion = unsubscribe
    }
  }

  if (typeof window.companion?.onAvatarUpdate === 'function') {
    const unsubscribe = window.companion.onAvatarUpdate((nextState) => {
      applyBackendAvatarState(nextState)
    })
    if (typeof unsubscribe === 'function') {
      unsubscribeAvatar = unsubscribe
    }
  }

  const voiceApi = window.companion?.voice
  let receivedVoiceStatusUpdate = false
  if (typeof voiceApi?.onStatusUpdate === 'function') {
    const unsubscribe = voiceApi.onStatusUpdate((status) => {
      if (['starting', 'ready', 'offline', 'error'].includes(status)) {
        receivedVoiceStatusUpdate = true
        voiceServerStatus.value = status
      }
    })
    if (typeof unsubscribe === 'function') {
      unsubscribeVoiceStatus = unsubscribe
    }
  }
  if (typeof voiceApi?.getStatus === 'function') {
    voiceServerStatus.value = 'starting'
    try {
      const status = await voiceApi.getStatus()
      if (!receivedVoiceStatusUpdate) {
        voiceServerStatus.value = ['starting', 'ready', 'offline', 'error'].includes(status)
          ? status
          : 'offline'
      }
    } catch {
      if (!receivedVoiceStatusUpdate) {
        voiceServerStatus.value = 'offline'
      }
    }
  } else {
    voiceServerStatus.value = 'offline'
  }

  let receivedVoiceDiagnosticsUpdate = false
  if (typeof voiceApi?.onDiagnosticsUpdate === 'function') {
    const unsubscribe = voiceApi.onDiagnosticsUpdate((snapshot) => {
      receivedVoiceDiagnosticsUpdate = true
      voiceDiagnostics.value = snapshot
    })
    if (typeof unsubscribe === 'function') {
      unsubscribeVoiceDiagnostics = unsubscribe
    }
  }
  if (typeof voiceApi?.getDiagnostics === 'function') {
    try {
      const snapshot = await voiceApi.getDiagnostics()
      if (!receivedVoiceDiagnosticsUpdate) {
        voiceDiagnostics.value = snapshot
      }
    } catch {
      // The offline default remains visible when diagnostics are unavailable.
    }
  }

  if (typeof window.companion?.getWindowState === 'function') {
    try {
      const state = await window.companion.getWindowState()
      if (['companion', 'chat'].includes(state?.mode)) {
        mode.value = state.mode
      }
    } catch {
      // The default Companion mode remains usable without restored state.
    }
  }
})

onBeforeUnmount(() => {
  idleManager.dispose()
  window.removeEventListener('pointerdown', recordActivity)
  window.removeEventListener('keydown', recordActivity)

  clearHideTimer()
  avatarEffectController.dispose()
  unsubscribeVoiceSession()
  voiceSessionController.dispose()
  voiceService.dispose()
  unsubscribeRuntime()
  runtimeStore.dispose()
  if (unsubscribeCompanion !== null) {
    unsubscribeCompanion()
  }
  if (unsubscribeAvatar !== null) {
    unsubscribeAvatar()
  }
  if (unsubscribeVoiceStatus !== null) {
    unsubscribeVoiceStatus()
  }
  if (unsubscribeVoiceDiagnostics !== null) {
    unsubscribeVoiceDiagnostics()
  }
})
</script>

<template>
  <CompanionLayout
    :mode="mode"
    :data-avatar-runtime-status="runtimeSnapshot.status"
    @change-mode="changeMode"
  >
    <template #avatar>
      <CompanionAvatar
        :avatar-state="avatarState"
        :emotion="avatarEmotion"
        :runtime-store="runtimeStore"
      />
    </template>
    <template #history>
      <ChatHistory :messages="messages" />
    </template>
    <template #bubble>
      <ChatBubble
        :message="bubbleMessage"
        message-source="instant"
        @close="hideMessage"
      />
    </template>
    <template #input>
      <ChatInput
        :model-value="inputMessage"
        :disabled="requestState === 'sending'"
        @update:model-value="updateInputMessage"
        @send="sendInputMessage"
      />
    </template>
    <template #controls>
    <VoiceDiagnostics :diagnostics="voiceDiagnostics" />
    <VoiceSessionStatus
      :session="voiceSession"
      :output-error="voiceOutputError"
    />
    <VoiceButton
      :state="voiceButtonState"
      :server-status="voiceServerStatus"
      :disabled="requestState === 'sending' || voiceButtonState === 'processing'"
      @activate="startVoiceInput"
    />
    <button
      type="button"
      class="new-conversation"
      data-testid="new-conversation"
      :disabled="requestState === 'sending'"
      aria-label="Start a new conversation"
      @click="resetConversation"
    >
      新会话
    </button>
    <button
      type="button"
      class="hide-window"
      data-testid="hide-window"
      aria-label="Hide Companion"
      @click="hideDesktopWindow"
    >
      —
    </button>
    </template>
  </CompanionLayout>
</template>
