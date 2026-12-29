<script setup>
import ClassMenu from "./ClassMenu.vue";
import UserMenu from "./UserMenu.vue";
import { session } from "@/stores/session";
</script>

<template>
  <header class="top"><div class="in">
    <template v-if="session.student">
      <RouterLink class="brand" :to="{ name: 'home' }">CodeClass</RouterLink>
      <RouterLink :to="{ name: 'home' }">Темы</RouterLink>
      <RouterLink :to="{ name: 'scores' }">Мои баллы</RouterLink>
      <div class="right"><UserMenu /></div>
    </template>
    <template v-else-if="session.teacher">
      <RouterLink class="brand" :to="{ name: 'teacher' }">CodeClass</RouterLink>
      <RouterLink :to="{ name: 'topics' }">Темы и задачи</RouterLink>
      <RouterLink :to="{ name: 'works' }">Проверка работ</RouterLink>
      <RouterLink :to="{ name: 'activity' }">Журнал действий</RouterLink>
      <div class="right"><ClassMenu /><UserMenu /></div>
    </template>
    <template v-else>
      <RouterLink class="brand" :to="{ name: 'login' }">CodeClass</RouterLink>
      <div class="right">
        <RouterLink :to="{ name: 'login' }">Ученику</RouterLink>
        <RouterLink :to="{ name: 'teacher_login' }">Учителю</RouterLink>
      </div>
    </template>
  </div></header>
</template>
