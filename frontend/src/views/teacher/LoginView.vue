<script setup>
import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { teacher as api } from "@/api/teacher";
import ErrorBox from "@/components/ErrorBox.vue";
import FormField from "@/components/FormField.vue";
import { useForm } from "@/composables/useForm";
import { setTitle } from "@/composables/usePage";
import { loadSession } from "@/stores/session";

const route = useRoute(), router = useRouter();
const username = ref(""), password = ref("");
const { error, busy, send } = useForm();
setTitle("Вход для учителя");

const login = () => send(async () => {
  await api.login(username.value, password.value);
  await loadSession();
  const next = String(route.query.next || "");
  router.push(/^\/(?![/\\])/.test(next) ? next : { name: "teacher" });     // только адреса этого сайта
});
</script>

<template>
  <div class="card"><h1>Вход для учителя</h1>
    <ErrorBox :text="error" />
    <form @submit.prevent="login">
      <FormField v-slot="{ id }" label="Логин">
        <input :id="id" v-model="username" autocomplete="username" required autofocus></FormField>
      <FormField v-slot="{ id }" label="Пароль">
        <input :id="id" v-model="password" type="password" autocomplete="current-password" required></FormField>
      <button class="btn" :disabled="busy">Войти</button>
    </form>
  </div>
</template>
