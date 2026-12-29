<script setup>
/* Имя в шапке: профиль и выход. Одинаково для ученика и учителя. */
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import DropMenu from "./DropMenu.vue";
import { logout, session } from "@/stores/session";

const router = useRouter();
const busy = ref(false);
const label = computed(() => session.student ? `${session.student.name}, ${session.student.school_class}` : session.teacher.name);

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
  <DropMenu title="Пользователь" :label="label">
    <RouterLink :to="{ name: 'profile' }">Профиль</RouterLink>
    <button type="button" :disabled="busy" @click="leave">Выйти</button>
  </DropMenu>
</template>
