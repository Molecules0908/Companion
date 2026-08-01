export const DEFAULT_BACKEND_URL = 'http://localhost:8000'
export const DEFAULT_USER_ID = 'desktop-user'


export function createBackendClient({
  baseUrl,
  userId,
  fetchImpl = globalThis.fetch,
  env = process.env,
} = {}) {
  const resolvedBaseUrl = (
    baseUrl || env.COMPANION_BACKEND_URL || DEFAULT_BACKEND_URL
  ).replace(/\/+$/, '')
  const resolvedUserId = (
    userId || env.COMPANION_USER_ID || DEFAULT_USER_ID
  )

  return Object.freeze({
    async sendMessage({ message, conversationId } = {}) {
      const body = {
        user_id: resolvedUserId,
        message,
      }
      if (conversationId) {
        body.conversation_id = conversationId
      }

      const response = await fetchImpl(`${resolvedBaseUrl}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(body),
      })

      if (!response.ok) {
        throw new Error(
          `Backend request failed with status ${response.status}`,
        )
      }

      return response.json()
    },
  })
}
