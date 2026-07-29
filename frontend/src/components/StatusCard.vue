<script setup>
defineProps({
  name: {
    type: String,
    required: true,
  },
  personality: {
    type: String,
    required: true,
  },
  onlineStatus: {
    type: String,
    required: true,
  },
  companionStatus: {
    type: String,
    required: true,
  },
})
</script>

<template>
  <section class="status-card" aria-labelledby="companion-name">
    <div class="status-card__eyebrow">
      <span class="status-card__presence" aria-hidden="true"></span>
      {{ onlineStatus }}
    </div>
    <h1 id="companion-name">{{ name }}</h1>
    <p class="status-card__companion-status">{{ companionStatus }}</p>
    <p class="status-card__personality">{{ personality }}</p>
  </section>
</template>
