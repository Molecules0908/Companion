const MIN_DISPLAY_TIME = 3000
const MAX_DISPLAY_TIME = 15000
const DISPLAY_TIME_PER_CHARACTER = 80


export function calculateDisplayTime(message) {
  const length = typeof message === 'string' ? message.length : 0
  return Math.min(
    MAX_DISPLAY_TIME,
    Math.max(
      MIN_DISPLAY_TIME,
      MIN_DISPLAY_TIME + length * DISPLAY_TIME_PER_CHARACTER,
    ),
  )
}
