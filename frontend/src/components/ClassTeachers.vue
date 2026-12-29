<script setup>
/* Кто ведёт класс. Доступ открывает и закрывает любой учитель этого класса. */
import { ref } from "vue";
import ErrorBox from "./ErrorBox.vue";
import { teacher as api } from "@/api/teacher";
import { sure } from "@/composables/confirm";
import { useForm } from "@/composables/useForm";

const props = defineProps({ schoolClass: Object });     // ответ api.schoolClass
const emit = defineEmits(["changed", "left"]);          // changed: текст сообщения
const chosen = ref("");
const { error, busy, send } = useForm();

const add = () => send(async () => {
  await api.addClassTeacher(props.schoolClass.id, chosen.value);
  chosen.value = "";
  emit("changed", "Доступ к классу открыт.");
});
const question = t => t.is_me
  ? `Отказаться от класса ${props.schoolClass.name}? Вы перестанете его видеть. Вернуть доступ сможет другой учитель класса.`
  : `Закрыть доступ к классу ${props.schoolClass.name} (${t.name})?`;
const remove = t => sure(question(t)) && send(async () => {
  await api.removeClassTeacher(props.schoolClass.id, t.id);
  t.is_me ? emit("left") : emit("changed", "Доступ к классу закрыт.");
});
</script>

<template>
  <details class="card">
    <summary>Учителя: {{ schoolClass.teachers.map(t => t.is_me ? "вы" : t.name).join(", ") }}</summary>
    <p class="muted small-text">Только они видят учеников, ПИН-коды и работы этого класса.</p>
    <ErrorBox :text="error" />
    <ul class="list">
      <li v-for="t in schoolClass.teachers" :key="t.id" class="row between">
        <span>{{ t.name }}{{ t.is_me ? " (вы)" : "" }}</span>
        <button v-if="schoolClass.teachers.length > 1" type="button" class="btn plain small" :disabled="busy"
                :aria-label="t.is_me ? null : `Закрыть доступ: ${t.name}`" @click="remove(t)">{{ t.is_me ? "Отказаться от класса" : "Закрыть доступ" }}</button></li></ul>
    <form v-if="schoolClass.colleagues.length" class="row" @submit.prevent="add">
      <select v-model="chosen" aria-label="Учитель, которому открыть класс" required>
        <option value="" disabled>Выберите учителя</option>
        <option v-for="t in schoolClass.colleagues" :key="t.id" :value="t.id">{{ t.name }}</option></select>
      <button class="btn second small" :disabled="busy">Открыть доступ</button></form>
  </details>
</template>
