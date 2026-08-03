const VALID_STATUSES = new Set(['starting', 'ready', 'offline', 'error'])
const DIAGNOSTICS_VERSION = '0.64'


function isUtcIsoTimestamp(value) {
  if (typeof value !== 'string') return false
  const parsed = new Date(value)
  return !Number.isNaN(parsed.getTime()) && parsed.toISOString() === value
}


export function createVoiceRuntimeSnapshot({
  status = 'offline',
  pid = null,
  uptime = 0,
  version = DIAGNOSTICS_VERSION,
  lastHealthCheck = null,
  restartCount = 0,
  lastError = null,
} = {}) {
  if (!VALID_STATUSES.has(status)) {
    throw new Error(`Invalid Voice runtime status: ${status}`)
  }
  if (pid !== null && (!Number.isInteger(pid) || pid <= 0)) {
    throw new Error('Voice runtime pid must be a positive integer or null')
  }
  if (!Number.isFinite(uptime) || uptime < 0) {
    throw new Error('Voice runtime uptime must be a non-negative number')
  }
  if (version !== DIAGNOSTICS_VERSION) {
    throw new Error('Voice runtime version must be 0.64')
  }
  if (lastHealthCheck !== null && !isUtcIsoTimestamp(lastHealthCheck)) {
    throw new Error('Voice runtime lastHealthCheck must be a UTC ISO string or null')
  }
  if (!Number.isInteger(restartCount) || restartCount < 0) {
    throw new Error('Voice runtime restartCount must be a non-negative integer')
  }
  if (lastError !== null && typeof lastError !== 'string') {
    throw new Error('Voice runtime lastError must be a string or null')
  }

  return Object.freeze({
    status,
    pid,
    uptime,
    version,
    lastHealthCheck,
    restartCount,
    lastError,
  })
}
