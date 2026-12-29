<script setup>
defineProps({ result: Object });     // {out, error} или null
</script>

<template>
  <div v-if="result" class="output" aria-live="polite">
    <pre v-if="result.out" class="out">{{ result.out }}</pre>
    <pre v-if="result.error" class="err">{{ result.error }}</pre>
    <p v-if="!result.out && !result.error" class="muted">Программа выполнена, но ничего не вывела.</p>
  </div>
</template>
