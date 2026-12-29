<script setup>
defineProps({ text: { type: String, default: "" } });
</script>

<template>
  <div v-if="text" class="alert" role="alert">{{ text }}</div>
</template>
