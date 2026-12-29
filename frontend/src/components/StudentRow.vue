<script setup>
/* Ученик в таблице класса. Кнопка «Изменить» превращает строку в форму. */
import { ref } from "vue";
import { teacher as api } from "@/api/teacher";
import { sure } from "@/composables/confirm";
import { useForm } from "@/composables/useForm";

const props = defineProps({ student: Object, classId: Number, classes: Array, tasks: Array, columns: Number });
const emit = defineEmits(["changed"]);     // текст сообщения
const form = ref(null);                    // null: строка только показывает данные
const { errors, error, busy, send } = useForm();

function edit() {
  const { last_name, first_name, pin } = props.student;
  errors.value = {};
  error.value = "";
  form.value = { last_name, first_name, pin, school_class: props.classId };
}
const save = () => send(async () => {
  await api.saveStudent(props.student.id, form.value);
  form.value = null;
  emit("changed", "Сохранено.");
});
const toArchive = () => sure(`Убрать ученика в архив (${props.student.name})? Он не сможет войти на сайт. Работы и баллы сохранятся.`) && send(async () => {
  await api.archiveStudent(props.student.id);
  emit("changed", "Ученик убран в архив.");
});
/** Шкалу пишем, только если она не та, что сейчас у задачи (её меняли после сдачи). */
const scoreText = (w, task) => w.max_score === task.max_score ? `${w.score}` : `${w.score} из ${w.max_score}`;
const workText = (w, task) =>
  w.checked ? scoreText(w, task) : w.score == null ? "проверить" : `${scoreText(w, task)}, проверить`;
const messages = () => Object.values(errors.value).flat().join(" ") || error.value;
</script>

<template>
  <tr v-if="!form">
    <td>{{ student.name }}{{ " " }}<span v-if="student.is_locked" class="tag bad">Вход временно закрыт</span></td>
    <td class="mono">{{ student.pin }}</td>
    <td v-for="(w, i) in student.works" :key="i" class="num">
      <RouterLink v-if="w" :to="{ name: 'work', params: { id: w.id } }" class="tag" :class="w.checked ? 'ok' : 'warn'">{{ workText(w, tasks[i]) }}</RouterLink>
      <span v-else class="muted small-text">не сдано</span></td>
    <td class="end"><button type="button" class="btn second small" :aria-label="`Изменить: ${student.name}`" @click="edit">Изменить</button></td>
  </tr>
  <tr v-else><td :colspan="columns">
    <form class="row end" @submit.prevent="save" @keydown.esc="form = null">
      <label class="grow">Фамилия<input v-model="form.last_name" maxlength="60" required></label>
      <label class="grow">Имя<input v-model="form.first_name" maxlength="60" required></label>
      <label>ПИН-код<input v-model="form.pin" class="mono" inputmode="numeric" maxlength="4" size="6" required></label>
      <label>Класс<select v-model="form.school_class">
        <option v-for="c in classes" :key="c.id" :value="c.id">{{ c.name }}</option></select></label>
      <button class="btn small" :disabled="busy">Сохранить</button>
      <button type="button" class="btn second small" :disabled="busy" @click="form = null">Отмена</button>
      <button type="button" class="btn second small" :disabled="busy" @click="toArchive">В архив</button>
    </form>
    <div v-if="messages()" class="error" role="alert">{{ messages() }}</div>
    <div v-if="student.is_locked" class="help">После сохранения ученик снова сможет войти.</div>
  </td></tr>
</template>
