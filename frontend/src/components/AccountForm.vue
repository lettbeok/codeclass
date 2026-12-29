<script setup>
/* Учётная запись учителя, создаётся один раз при первом запуске. */
import { reactive } from "vue";
import ErrorBox from "./ErrorBox.vue";
import FormField from "./FormField.vue";
import { useForm } from "@/composables/useForm";

const props = defineProps({ save: { type: Function, required: true }, button: String });
const empty = { last_name: "", first_name: "", username: "", password1: "", password2: "" };
const form = reactive({ ...empty });
const { errors, error, busy, send } = useForm();

const submit = () => send(async () => {
  await props.save({ ...form });
  Object.assign(form, empty);
});
</script>

<template>
  <form @submit.prevent="submit">
    <ErrorBox :text="error" />
    <FormField v-slot="{ id }" label="Фамилия" :errors="errors.last_name">
      <input :id="id" v-model="form.last_name" maxlength="150"></FormField>
    <FormField v-slot="{ id }" label="Имя" :errors="errors.first_name">
      <input :id="id" v-model="form.first_name" maxlength="150"></FormField>
    <FormField v-slot="{ id }" label="Логин" :errors="errors.username" help="Латинские буквы и цифры, без пробелов.">
      <input :id="id" v-model="form.username" maxlength="150" autocomplete="username" required></FormField>
    <FormField v-slot="{ id }" label="Пароль" :errors="errors.password1" help="Не короче 8 символов.">
      <input :id="id" v-model="form.password1" type="password" autocomplete="new-password" required></FormField>
    <FormField v-slot="{ id }" label="Подтверждение пароля" :errors="errors.password2" help="Введите пароль ещё раз.">
      <input :id="id" v-model="form.password2" type="password" autocomplete="new-password" required></FormField>
    <button class="btn" :disabled="busy">{{ button }}</button>
  </form>
</template>
