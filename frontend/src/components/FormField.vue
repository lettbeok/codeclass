<script setup>
/* Подпись, поле, ошибки и подсказка. Само поле передаётся в слот и получает id. */
import { useId } from "vue";

defineProps({ label: String, help: String, errors: Array });
const id = useId();
</script>

<template>
  <div class="field">
    <label :for="id">{{ label }}</label>
    <slot :id="id" />
    <ul v-if="errors?.length" class="errorlist"><li v-for="e in errors" :key="e">{{ e }}</li></ul>
    <div v-if="help" class="help">{{ help }}</div>
  </div>
</template>
