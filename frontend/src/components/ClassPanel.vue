<script setup>
/* Выбранный класс: ученики с баллами, их правка и добавление. */
import { nextTick, ref, useTemplateRef, watch } from "vue";
import ClassTeachers from "./ClassTeachers.vue";
import ErrorBox from "./ErrorBox.vue";
import StudentRow from "./StudentRow.vue";
import { teacher as api } from "@/api/teacher";
import { sure } from "@/composables/confirm";
import { useForm } from "@/composables/useForm";
import { usePage } from "@/composables/usePage";
import { say } from "@/stores/flash";

const props = defineProps({ id: Number, classes: Array });
const emit = defineEmits(["changed", "removed"]);
const { data, error, reload } = usePage(() => api.schoolClass(props.id), d => d.name);
const { error: formError, busy, send } = useForm();

const empty = () => ({ last_name: "", first_name: "" });
const form = ref(empty()), added = ref(""), lastName = useTemplateRef("lastName");
async function focus() {
  await nextTick();
  lastName.value?.focus();
}
watch(data, (now, before) => { if (!before && !now.students.length) focus(); });     // новый класс: сразу вводим учеников

async function refresh(text) {
  await reload();
  say(text);
  emit("changed");
}
const add = () => send(async () => {
  added.value = "";
  const { last_name, first_name } = form.value;
  await api.addStudent(props.id, form.value);
  form.value = empty();
  await refresh("");
  added.value = `Добавлен: ${last_name} ${first_name}`;
  focus();
});
const toArchive = () => sure(`Убрать класс ${data.value.name} в архив? Его ученики не смогут войти на сайт. Работы и баллы сохранятся.`) && send(async () => {
  await api.archiveClass(props.id);
  say("Класс убран в архив.");
  emit("removed");
});
function left() {
  say("Вы больше не ведёте этот класс.");
  emit("removed");
}
</script>

<template>
  <ErrorBox :text="error || formError" />
  <template v-if="data">
    <section class="card">
      <div class="head"><h2>{{ data.name }} <span class="muted small-text">учеников: {{ data.students.length }}</span></h2>
        <RouterLink v-if="data.students.length" class="btn plain small" :to="{ name: 'class_pins', params: { id } }">Напечатать ПИН-коды</RouterLink></div>
      <form class="row add-student" @submit.prevent="add">
        <input ref="lastName" v-model="form.last_name" aria-label="Фамилия" placeholder="Фамилия" maxlength="60" autocomplete="off" required>
        <input v-model="form.first_name" aria-label="Имя" placeholder="Имя" maxlength="60" autocomplete="off" required>
        <button class="btn small" :disabled="busy">Добавить</button>
        <span class="muted small-text" role="status">{{ added }}</span>
      </form>
      <div v-if="data.students.length" class="scroll"><table>
        <thead><tr><th>Ученик</th><th>ПИН-код</th><th v-for="t in data.tasks" :key="t.id" class="num">{{ t.name }}
          <span class="muted">из {{ t.max_score }}{{ t.is_archived ? ", в архиве" : "" }}</span></th><td></td></tr></thead>
        <tbody><StudentRow v-for="s in data.students" :key="s.id" :student="s" :class-id="id" :classes="classes"
                           :tasks="data.tasks" :columns="data.tasks.length + 3" @changed="refresh" /></tbody></table></div>
    </section>
    <ClassTeachers :school-class="data" @changed="refresh" @left="left" />
    <button type="button" class="btn plain small" :disabled="busy" @click="toArchive">Убрать класс {{ data.name }} в архив</button>
  </template>
</template>
