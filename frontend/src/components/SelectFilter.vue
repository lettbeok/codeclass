<script setup>
/* Выпадающий список в строке фильтров. */
import { useId } from "vue";

defineProps({ label: String, options: Array, empty: String });
const model = defineModel();
const id = useId();
</script>

<template>
  <div class="grow"><label class="label" :for="id">{{ label }}</label>
    <select :id="id" v-model="model"><option value="">{{ empty }}</option>
      <option v-for="o in options" :key="o.id" :value="String(o.id)">{{ o.name }}</option></select></div>
</template>
