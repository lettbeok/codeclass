<script setup>
import { useRoute } from "vue-router";

defineProps({ page: Object });       // {number, pages}
const route = useRoute();
const to = number => ({ query: { ...route.query, page: number } });
</script>

<template>
  <div v-if="page.pages > 1" class="row">
    <RouterLink v-if="page.number > 1" :to="to(page.number - 1)">← Новее</RouterLink>
    <span class="muted">Страница {{ page.number }} из {{ page.pages }}</span>
    <RouterLink v-if="page.number < page.pages" :to="to(page.number + 1)">Раньше →</RouterLink>
  </div>
</template>
