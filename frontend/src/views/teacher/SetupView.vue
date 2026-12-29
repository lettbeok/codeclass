<script setup>
import { useRouter } from "vue-router";
import { teacher as api } from "@/api/teacher";
import AccountForm from "@/components/AccountForm.vue";
import { setTitle } from "@/composables/usePage";
import { sayNext } from "@/stores/flash";
import { loadSession } from "@/stores/session";

const router = useRouter();
setTitle("Первый запуск");

async function save(form) {
  await api.setup(form);
  await loadSession();
  sayNext("Готово. Создайте первый класс. В «Темах» уже есть пример, его можно изменить или убрать в архив.");
  router.push({ name: "teacher" });
}
</script>

<template>
  <h1>Первый запуск</h1>
  <div class="card"><h2>Создайте учётную запись учителя</h2><AccountForm :save="save" button="Создать и войти" /></div>
</template>
