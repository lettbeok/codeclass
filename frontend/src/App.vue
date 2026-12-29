<script setup>
import { useRoute } from "vue-router";
import SiteHeader from "@/components/SiteHeader.vue";
import { flash } from "@/stores/flash";

const route = useRoute();
</script>

<template>
  <SiteHeader />
  <main :class="route.meta.width">
    <div v-if="flash.text" class="msg" role="status">{{ flash.text }}</div>
    <!-- key: при переходе с одной задачи на другую страница создаётся заново -->
    <RouterView :key="route.path" />
  </main>
</template>
