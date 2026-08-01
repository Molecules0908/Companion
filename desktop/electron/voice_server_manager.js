import { spawn as spawnCommand } from 'node:child_process'

import { createVoiceRuntimeSnapshot } from './voice_runtime_snapshot.js'


export const VoiceServerStatus = Object.freeze({
  STARTING: 'starting',
  READY: 'ready',
  OFFLINE: 'offline',
  ERROR: 'error',
})


export async function terminateVoiceServerProcess(child, {
  platform = process.platform,
  timeoutMs = 3_000,
} = {}) {
  if (child === null || child.killed) return
  if (typeof child.pid !== 'number') {
    child.kill()
    return
  }

  await new Promise((resolve) => {
    let completed = false
    const finish = () => {
      if (completed) return
      completed = true
      clearTimeout(timeout)
      resolve()
    }
    const timeout = setTimeout(finish, timeoutMs)
    child.once('exit', finish)
    child.once('error', finish)
    if (platform === 'win32') {
      const killer = spawnCommand(
        'taskkill',
        ['/pid', String(child.pid), '/T', '/F'],
        { windowsHide: true, stdio: 'ignore' },
      )
      killer.once('error', () => {
        if (!child.killed) child.kill()
      })
    } else {
      child.kill('SIGTERM')
    }
  })
}


export function createVoiceServerManager({
  spawnProcess,
  checkHealth: performHealthCheck,
  healthIntervalMs = 5_000,
  restartDelayMs = 1_000,
  failureThreshold = 2,
  maxRestarts = 3,
  startupHealthAttempts = 40,
  startupPollIntervalMs = 250,
  schedule = setTimeout,
  cancelSchedule = clearTimeout,
  sleep = (milliseconds) => new Promise((resolve) => setTimeout(resolve, milliseconds)),
  terminateProcess: terminateChild = terminateVoiceServerProcess,
  now = () => Date.now(),
} = {}) {
  let status = VoiceServerStatus.OFFLINE
  let childProcess = null
  let healthTimer = null
  let consecutiveFailures = 0
  let restartCount = 0
  let stopping = false
  let recoveryPromise = null
  let lifecycleGeneration = 0
  let processStartedAt = null
  let diagnosticsRestartCount = 0
  let lastHealthCheck = null
  let lastError = null
  const subscribers = new Set()
  const diagnosticsSubscribers = new Set()

  const getDiagnostics = () => createVoiceRuntimeSnapshot({
    status,
    pid: Number.isInteger(childProcess?.pid) && childProcess.pid > 0
      ? childProcess.pid
      : null,
    uptime: childProcess !== null && processStartedAt !== null
      ? Math.max(0, now() - processStartedAt)
      : 0,
    lastHealthCheck,
    restartCount: diagnosticsRestartCount,
    lastError,
  })

  const publishDiagnostics = () => {
    const snapshot = getDiagnostics()
    for (const subscriber of diagnosticsSubscribers) subscriber(snapshot)
  }

  const setStatus = (nextStatus) => {
    if (status === nextStatus) return
    status = nextStatus
    for (const subscriber of subscribers) subscriber(status)
    publishDiagnostics()
  }

  const clearHealthTimer = () => {
    if (healthTimer !== null) {
      cancelSchedule(healthTimer)
      healthTimer = null
    }
  }

  const terminateProcess = async () => {
    const processToStop = childProcess
    childProcess = null
    processStartedAt = null
    publishDiagnostics()
    if (processToStop !== null && !processToStop.killed) {
      await terminateChild(processToStop)
    }
  }

  const rawHealthCheck = async () => {
    let healthy = false
    let healthError = null
    try {
      healthy = await performHealthCheck()
    } catch (error) {
      healthError = error instanceof Error ? error.message : String(error)
    }
    lastHealthCheck = new Date(now()).toISOString()
    if (healthy) {
      lastError = null
    } else {
      lastError = healthError ?? 'Voice Server health check failed'
    }
    publishDiagnostics()
    return healthy
  }

  const waitUntilHealthy = async () => {
    for (let attempt = 0; attempt < startupHealthAttempts; attempt += 1) {
      if (await rawHealthCheck()) return true
      if (attempt + 1 < startupHealthAttempts) {
        await sleep(startupPollIntervalMs)
      }
    }
    return false
  }

  let recover

  const handleUnexpectedExit = (ownedProcess, error) => {
    if (stopping || ownedProcess !== childProcess) return
    childProcess = null
    processStartedAt = null
    lastError = error.message
    clearHealthTimer()
    if (status === VoiceServerStatus.READY) {
      setStatus(VoiceServerStatus.OFFLINE)
      void recover()
    } else {
      publishDiagnostics()
    }
  }

  const launch = async (operationGeneration) => {
    clearHealthTimer()
    if (stopping || operationGeneration !== lifecycleGeneration) return false
    setStatus(VoiceServerStatus.STARTING)
    let spawnedProcess
    try {
      spawnedProcess = spawnProcess()
      childProcess = spawnedProcess
      processStartedAt = now()
      publishDiagnostics()
      spawnedProcess.once('exit', (code, signal) => handleUnexpectedExit(
        spawnedProcess,
        new Error(`Voice Server process exited (${code ?? signal ?? 'unknown'})`),
      ))
      spawnedProcess.once('error', (error) => handleUnexpectedExit(
        spawnedProcess,
        error instanceof Error ? error : new Error(String(error)),
      ))
    } catch (error) {
      childProcess = null
      processStartedAt = null
      lastError = error instanceof Error ? error.message : String(error)
      publishDiagnostics()
      setStatus(VoiceServerStatus.OFFLINE)
      return false
    }

    const healthy = await waitUntilHealthy()
    if (
      !healthy
      || stopping
      || operationGeneration !== lifecycleGeneration
      || childProcess !== spawnedProcess
    ) {
      if (childProcess === spawnedProcess) await terminateProcess()
      if (operationGeneration === lifecycleGeneration) {
        setStatus(VoiceServerStatus.OFFLINE)
      }
      return false
    }

    consecutiveFailures = 0
    setStatus(VoiceServerStatus.READY)
    scheduleHealthCheck()
    return true
  }

  const scheduleHealthCheck = () => {
    clearHealthTimer()
    if (status !== VoiceServerStatus.READY || stopping) return
    healthTimer = schedule(async () => {
      healthTimer = null
      await manager.checkHealth()
      if (status === VoiceServerStatus.READY) scheduleHealthCheck()
    }, healthIntervalMs)
  }

  recover = async () => {
    if (recoveryPromise !== null) {
      await recoveryPromise
      if (!stopping && status === VoiceServerStatus.OFFLINE) {
        return recover()
      }
      return status === VoiceServerStatus.READY
    }
    const recoveryGeneration = lifecycleGeneration
    const currentRecovery = (async () => {
      while (
        !stopping
        && recoveryGeneration === lifecycleGeneration
        && restartCount < maxRestarts
      ) {
        restartCount += 1
        await sleep(restartDelayMs)
        if (stopping || recoveryGeneration !== lifecycleGeneration) return false
        diagnosticsRestartCount += 1
        publishDiagnostics()
        await terminateProcess()
        if (await launch(recoveryGeneration)) {
          return true
        }
      }
      if (!stopping) {
        if (lastError === null) {
          lastError = 'Voice Server automatic recovery exhausted'
          publishDiagnostics()
        }
        setStatus(VoiceServerStatus.ERROR)
      }
      return false
    })()
    recoveryPromise = currentRecovery
    try {
      return await currentRecovery
    } finally {
      if (recoveryPromise === currentRecovery) recoveryPromise = null
    }
  }

  const manager = Object.freeze({
    async start() {
      if (status === VoiceServerStatus.READY) return true
      stopping = false
      restartCount = 0
      diagnosticsRestartCount = 0
      lastHealthCheck = null
      lastError = null
      publishDiagnostics()
      lifecycleGeneration += 1
      const operationGeneration = lifecycleGeneration
      const started = await launch(operationGeneration)
      if (
        !started
        && !stopping
        && operationGeneration === lifecycleGeneration
      ) {
        return recover()
      }
      return started
    },
    async stop() {
      stopping = true
      lifecycleGeneration += 1
      clearHealthTimer()
      lastError = null
      setStatus(VoiceServerStatus.OFFLINE)
      await terminateProcess()
    },
    async restart() {
      stopping = true
      lifecycleGeneration += 1
      const restartGeneration = lifecycleGeneration
      clearHealthTimer()
      lastError = null
      setStatus(VoiceServerStatus.OFFLINE)
      await terminateProcess()
      await sleep(restartDelayMs)
      if (restartGeneration !== lifecycleGeneration) return false
      stopping = false
      restartCount = 0
      return launch(restartGeneration)
    },
    async checkHealth() {
      if (status !== VoiceServerStatus.READY) return false
      if (await rawHealthCheck()) {
        consecutiveFailures = 0
        restartCount = 0
        return true
      }
      consecutiveFailures += 1
      if (consecutiveFailures >= failureThreshold) {
        setStatus(VoiceServerStatus.OFFLINE)
        await recover()
      }
      return false
    },
    getStatus() {
      return status
    },
    getDiagnostics,
    subscribe(callback) {
      subscribers.add(callback)
      return () => subscribers.delete(callback)
    },
    subscribeDiagnostics(callback) {
      diagnosticsSubscribers.add(callback)
      return () => diagnosticsSubscribers.delete(callback)
    },
  })

  return manager
}
