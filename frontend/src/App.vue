<script setup>
import { reactive } from "vue"

import ChatPanel from "./components/ChatPanel.vue"
import CompanionAvatar from "./components/CompanionAvatar.vue"
import StatusCard from "./components/StatusCard.vue"

const companion = reactive({
  name: "Companion",
  personality: "Patient, friendly, and always ready to listen.",
  onlineStatus: "Online",
  companionStatus: "Here with you",
  avatarState: "idle",
})

function updateAvatarState(state) {
  companion.avatarState = state
}
</script>

<template>
  <div class="app-shell">
    <div class="ambient ambient--mint" aria-hidden="true"></div>
    <div class="ambient ambient--orange" aria-hidden="true"></div>

    <header class="site-header">
      <a class="brand" href="/" aria-label="Companion home">
        <span class="brand__mark" aria-hidden="true">C</span>
        <span>Companion</span>
      </a>
      <p>Your little corner of calm</p>
    </header>

    <main class="companion-space">
      <aside
        class="companion-region"
        data-testid="companion-region"
      >
        <div class="companion-region__label">
          <span aria-hidden="true"></span>
          Your companion
        </div>
        <CompanionAvatar
          :avatar-state="companion.avatarState"
          :companion-name="companion.name"
        />
        <StatusCard
          :name="companion.name"
          :personality="companion.personality"
          :online-status="companion.onlineStatus"
          :companion-status="companion.companionStatus"
        />
        <p class="companion-note">
          <span aria-hidden="true">♡</span>
          A gentle presence, whenever you need one.
        </p>
      </aside>

      <div class="chat-region" data-testid="chat-region">
        <ChatPanel
          @avatar-state-change="updateAvatarState"
        />
      </div>
    </main>

    <footer class="site-footer">
      <span>Companion demo</span>
      <span aria-hidden="true">·</span>
      <span>Made for quieter moments</span>
    </footer>
  </div>
</template>
