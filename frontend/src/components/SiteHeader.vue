<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { logout, session } from "@/stores/session";

const router = useRouter();
const busy = ref(false);

async function leave() {
  const next = session.teacher ? "teacher_login" : "login";
  busy.value = true;
  try {
    await logout();
    router.push({ name: next });
  } catch (e) {
    alert(e.message);
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <header class="top"><div class="in">
    <template v-if="session.student">
      <RouterLink class="brand" :to="{ name: 'home' }">CodeClass</RouterLink>
      <RouterLink :to="{ name: 'home' }">Темы</RouterLink>
      <RouterLink :to="{ name: 'scores' }">Мои баллы</RouterLink>
      <span class="right">{{ session.student.name }}, {{ session.student.school_class }}
        <button type="button" :disabled="busy" @click="leave">Выйти</button></span>
    </template>
    <template v-else-if="session.teacher">
      <RouterLink class="brand" :to="{ name: 'teacher' }">CodeClass</RouterLink>
      <RouterLink :to="{ name: 'teacher' }">Выбрать класс</RouterLink>
      <RouterLink :to="{ name: 'topics' }">Темы и задачи</RouterLink>
      <RouterLink :to="{ name: 'works' }">Проверка работ</RouterLink>
      <RouterLink :to="{ name: 'activity' }">Журнал действий</RouterLink>
      <span class="right">{{ session.teacher.name }}
        <button type="button" :disabled="busy" @click="leave">Выйти</button></span>
    </template>
    <template v-else>
      <RouterLink class="brand" :to="{ name: 'login' }">CodeClass</RouterLink>
      <span class="right">
        <RouterLink :to="{ name: 'login' }">Ученику</RouterLink>
        <RouterLink :to="{ name: 'teacher_login' }">Учителю</RouterLink>
      </span>
    </template>
  </div></header>
</template>
