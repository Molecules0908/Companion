function defaultApiBaseUrl() {
  return import.meta.env.VITE_API_BASE_URL || "/api"
}

const defaultAvatarState = {
  status: "idle",
  expression: "neutral",
  action: "none",
}

export function createChatClient({
  baseUrl,
  fetchImpl,
} = {}) {
  return async function chat({
    userId,
    message,
    conversationId = null,
  }) {
    const resolvedBaseUrl = (baseUrl ?? defaultApiBaseUrl()).replace(
      /\/$/,
      "",
    )
    const request = fetchImpl ?? fetch
    const response = await request(`${resolvedBaseUrl}/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        user_id: userId,
        message,
        conversation_id: conversationId,
      }),
    })

    if (!response.ok) {
      throw new Error(`Chat request failed (${response.status})`)
    }

    const data = await response.json()
    return {
      reply: data.reply,
      conversationId: data.conversation_id,
      avatarState: data.avatar_state ?? { ...defaultAvatarState },
    }
  }
}

export function sendChatMessage(payload) {
  return createChatClient()(payload)
}
