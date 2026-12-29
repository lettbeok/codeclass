<script setup>
import { setTitle } from "@/composables/usePage";
setTitle("Страница не найдена");
</script>

<template>
  <div class="card"><h1>Страница не найдена</h1><p><RouterLink to="/">На главную</RouterLink></p></div>
</template>
