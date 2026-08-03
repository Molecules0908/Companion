import path from 'node:path'
import { spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'

import {
  app,
  BrowserWindow,
  ipcMain,
  Menu,
  nativeImage,
  screen,
  Tray,
} from 'electron'

import { createBackendClient } from './backend_client.js'
import { createAvatarRuntimeBridge } from './avatar_runtime_bridge.js'
import { createTrayController } from './tray_controller.js'
import { createWindowController } from './window_controller.js'
import { createWindowStateStore } from './window_state_store.js'
import { createVoiceServerClient, isPcmWav } from './voice_server_client.js'
import { createVoiceServerManager } from './voice_server_manager.js'


const electronDirectory = path.dirname(fileURLToPath(import.meta.url))
const desktopRoot = path.resolve(electronDirectory, '..')
const preloadPath = path.join(electronDirectory, 'preload.js')
const trayIconPath = path.join(
  desktopRoot,
  'assets',
  'avatar',
  'idle.png',
)
const voiceServerRoot = path.resolve(desktopRoot, '..', 'voice-server')

let mainWindow = null
let tray = null
let windowController = createWindowController({
  getWindow: () => mainWindow,
})

const DEFAULT_MAX_VOICE_AUDIO_BYTES = 25 * 1024 * 1024
const DEFAULT_MAX_TTS_TEXT_LENGTH = 4_000


export function createWindowOptions() {
  return {
    width: 300,
    height: 300,
    frame: false,
    transparent: true,
    backgroundColor: '#00000000',
    alwaysOnTop: true,
    resizable: false,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: preloadPath,
    },
  }
}


export function sendMessage(browserWindow, message) {
  browserWindow.webContents.send('show-message', message)
}


export function createConversationSession({
  conversationId = null,
} = {}) {
  return {
    conversationId,
  }
}


export function registerChatHandler({
  ipc,
  backendClient,
  session = createConversationSession(),
}) {
  ipc.handle('send-chat', async (event, message) => {
    try {
      const result = await backendClient.sendMessage({
        message,
        conversationId: session.conversationId,
      })

      if (typeof result.conversation_id === 'string') {
        session.conversationId = result.conversation_id
      }

      if (result.voice_context === undefined) {
        event.sender.send('show-message', result.reply)
      } else {
        event.sender.send('show-message', result.reply, result.voice_context)
      }

      if (result.avatar_state !== undefined) {
        event.sender.send('update-avatar', result.avatar_state)
      }

      return result
    } catch (error) {
      console.error('Desktop chat request failed', error)
      event.sender.send('show-message', '连接失败')
      return { ok: false }
    }
  })
}


export function registerSessionResetHandler({ ipc, session }) {
  ipc.handle('reset-session', async () => {
    session.conversationId = null
  })
}


export function registerVoiceHandlers({
  ipc,
  voiceClient,
  getAuthorizedSender = () => mainWindow?.webContents,
  maxAudioBytes = DEFAULT_MAX_VOICE_AUDIO_BYTES,
  maxTtsTextLength = DEFAULT_MAX_TTS_TEXT_LENGTH,
}) {
  ipc.handle('voice:transcribe', async (event, audio) => {
    if (event.sender !== getAuthorizedSender()) {
      throw new Error('Unauthorized Voice transcription request')
    }
    validateVoiceAudioPayload(audio, maxAudioBytes)
    return voiceClient.transcribe(audio)
  })
  ipc.handle('voice:synthesize', async (event, request) => {
    if (event.sender !== getAuthorizedSender()) {
      throw new Error('Unauthorized Voice synthesis request')
    }
    const text = typeof request === 'string' ? request : request?.text
    const voiceContext = typeof request === 'string' ? undefined : request?.voiceContext
    validateVoiceSynthesisText(text, maxTtsTextLength)
    if (
      voiceContext !== undefined
      && (voiceContext === null || typeof voiceContext !== 'object' || Array.isArray(voiceContext))
    ) {
      throw new TypeError('Voice context must be an object')
    }
    const audioSource = voiceContext === undefined
      ? await voiceClient.synthesize(text.trim())
      : await voiceClient.synthesize(text.trim(), voiceContext)
    validateVoiceSynthesisResult(audioSource)
    return audioSource
  })
}

export function validateVoiceSynthesisText(text, maxLength) {
  if (typeof text !== 'string' || text.trim().length === 0) {
    throw new TypeError('Voice synthesis requires non-empty text')
  }
  if (text.length > maxLength) {
    throw new RangeError(`Voice synthesis text exceeds ${maxLength} characters`)
  }
}

export function validateVoiceSynthesisResult(audioSource) {
  const prefix = 'data:audio/wav;base64,'
  if (typeof audioSource !== 'string' || !audioSource.startsWith(prefix)) {
    throw new TypeError('Voice Server returned invalid TTS audio')
  }
  const bytes = Buffer.from(audioSource.slice(prefix.length), 'base64')
  if (!isPcmWav(bytes)) {
    throw new TypeError('Voice Server returned invalid TTS audio')
  }
}

export function validateVoiceAudioPayload(audio, maxAudioBytes) {
  if (
    audio === null
    || typeof audio !== 'object'
    || !ArrayBuffer.isView(audio.bytes)
    || audio.bytes.byteLength === 0
  ) {
    throw new TypeError('Voice transcription requires non-empty audio bytes')
  }
  if (audio.bytes.byteLength > maxAudioBytes) {
    throw new RangeError(`Voice audio exceeds ${maxAudioBytes} bytes`)
  }
  if (
    typeof audio.contentType !== 'string'
    || !audio.contentType.startsWith('audio/')
  ) {
    throw new TypeError('Voice transcription requires an audio content type')
  }
  if (
    typeof audio.filename !== 'string'
    || !/^[a-zA-Z0-9._-]{1,128}$/.test(audio.filename)
  ) {
    throw new TypeError('Voice transcription filename is invalid')
  }
}


export function registerVoiceStatusHandlers({ ipc, manager, broadcast }) {
  ipc.handle('get-voice-status', async () => manager.getStatus())
  return manager.subscribe((status) => {
    broadcast('voice-status-updated', status)
  })
}


export function registerVoiceDiagnosticsHandlers({ ipc, manager, broadcast }) {
  ipc.handle('get-voice-diagnostics', async () => manager.getDiagnostics())
  return manager.subscribeDiagnostics((snapshot) => {
    broadcast('voice-diagnostics-updated', snapshot)
  })
}


export async function startVoiceServerBeforeWindow({
  manager,
  createDesktopWindow = createWindow,
}) {
  try {
    await manager.start()
  } catch {
    // Desktop remains available when the optional local Voice Server is offline.
  }
  createDesktopWindow()
}


export function createVoiceShutdownHandler({ manager, quit }) {
  let stopping = false
  let stopped = false
  return (event) => {
    if (stopped) return
    event.preventDefault()
    if (stopping) return
    stopping = true
    void manager.stop().finally(() => {
      stopped = true
      quit()
    })
  }
}


export function spawnVoiceServerProcess(spawnProcess = spawn) {
  return spawnProcess(
    'uv',
    [
      'run', 'uvicorn', 'main:app',
      '--host', '127.0.0.1',
      '--port', '8001',
    ],
    {
      cwd: voiceServerRoot,
      windowsHide: true,
      stdio: 'ignore',
      env: {
        ...process.env,
        COMPANION_ASR_PROVIDER: 'funasr',
        COMPANION_ASR_DEVICE: 'auto',
        COMPANION_ASR_ALLOW_DOWNLOAD: 'true',
      },
    },
  )
}


export function registerWindowHandlers({ ipc, windowController, quit }) {
  ipc.handle('hide-window', async () => windowController.hideWindow())
  ipc.handle('show-window', async () => windowController.showWindow())
  ipc.handle('toggle-window', async () => windowController.toggleWindow())
  ipc.handle('quit-app', async () => quit())
}


export function registerWindowModeHandler({ ipc, windowController }) {
  ipc.handle('set-window-mode', async (_event, mode) => {
    windowController.setWindowMode(mode)
  })
}


export function registerWindowStateHandler({ ipc, windowController }) {
  ipc.handle('get-window-state', async () => windowController.getWindowState())
}


export function registerAvatarRuntimeHandlers({
  ipc,
  runtimeBridge,
  broadcast,
  getAuthorizedSender = () => mainWindow?.webContents,
}) {
  const publishHandler = (event, snapshot) => {
    if (event.sender !== getAuthorizedSender()) {
      return false
    }
    try {
      runtimeBridge.updateSnapshot(snapshot)
      return true
    } catch {
      return false
    }
  }
  ipc.on('publish-avatar-runtime', publishHandler)
  ipc.handle('get-avatar-runtime', async () => runtimeBridge.getSnapshot())
  return runtimeBridge.subscribe((snapshot) => {
    broadcast('avatar-runtime-updated', snapshot)
  })
}


export function resolveRendererTarget({
  isPackaged,
  devServerUrl,
  appRoot = desktopRoot,
}) {
  if (!isPackaged) {
    return {
      type: 'url',
      value: devServerUrl || 'http://localhost:5173',
    }
  }

  return {
    type: 'file',
    value: path.join(appRoot, 'dist', 'index.html'),
  }
}


export function createWindow() {
  mainWindow = new BrowserWindow(createWindowOptions())
  windowController.restoreState()
  windowController.trackPosition()
  const target = resolveRendererTarget({
    isPackaged: app.isPackaged,
    devServerUrl: process.env.VITE_DEV_SERVER_URL,
  })

  if (target.type === 'url') {
    mainWindow.loadURL(target.value)
  } else {
    mainWindow.loadFile(target.value)
  }

  mainWindow.on('closed', () => {
    mainWindow = null
  })

  if (tray === null) {
    const icon = nativeImage.createFromPath(trayIconPath)
    tray = createTrayController({
      icon,
      createTray: (trayIcon) => new Tray(trayIcon),
      buildMenu: (template) => Menu.buildFromTemplate(template),
      windowController,
      quit: () => app.quit(),
    })
  }

  return mainWindow
}


function bootstrap() {
  const session = createConversationSession()
  const runtimeBridge = createAvatarRuntimeBridge()
  const voiceClient = createVoiceServerClient()
  const voiceServerManager = createVoiceServerManager({
    spawnProcess: spawnVoiceServerProcess,
    checkHealth: () => voiceClient.checkHealth(),
  })

  registerChatHandler({
    ipc: ipcMain,
    backendClient: createBackendClient(),
    session,
  })
  registerSessionResetHandler({ ipc: ipcMain, session })
  registerVoiceHandlers({
    ipc: ipcMain,
    voiceClient,
  })
  registerVoiceStatusHandlers({
    ipc: ipcMain,
    manager: voiceServerManager,
    broadcast(channel, status) {
      mainWindow?.webContents.send(channel, status)
    },
  })
  registerVoiceDiagnosticsHandlers({
    ipc: ipcMain,
    manager: voiceServerManager,
    broadcast(channel, snapshot) {
      mainWindow?.webContents.send(channel, snapshot)
    },
  })
  registerAvatarRuntimeHandlers({
    ipc: ipcMain,
    runtimeBridge,
    broadcast(channel, snapshot) {
      mainWindow?.webContents.send(channel, snapshot)
    },
    getAuthorizedSender: () => mainWindow?.webContents,
  })
  app.whenReady().then(async () => {
    const stateStore = createWindowStateStore({
      filePath: path.join(app.getPath('userData'), 'window-state.json'),
    })
    windowController = createWindowController({
      getWindow: () => mainWindow,
      stateStore,
      getDisplayMatching: (bounds) => screen.getDisplayMatching(bounds),
    })
    registerWindowHandlers({
      ipc: ipcMain,
      windowController,
      quit: () => app.quit(),
    })
    registerWindowModeHandler({ ipc: ipcMain, windowController })
    registerWindowStateHandler({ ipc: ipcMain, windowController })
    await startVoiceServerBeforeWindow({ manager: voiceServerManager })

    app.on('activate', () => {
      if (BrowserWindow.getAllWindows().length === 0) {
        createWindow()
      }
    })
  })

  app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') {
      app.quit()
    }
  })
  app.on('before-quit', createVoiceShutdownHandler({
    manager: voiceServerManager,
    quit: () => app.quit(),
  }))
}


if (process.env.VITEST !== 'true') {
  bootstrap()
}
