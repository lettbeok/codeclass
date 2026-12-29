<script setup>
/* Выбранный класс: ученики с баллами, их правка и добавление. */
import { computed, nextTick, ref, useTemplateRef } from "vue";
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

const names = ref(""), badLines = ref([]), opened = ref(false), namesInput = useTemplateRef("namesInput");
const adding = computed(() => opened.value || !data.value.students.length);     // в пустом классе форма открыта сразу
async function openForm() {
  opened.value = true;
  await nextTick();
  namesInput.value.focus();
}
function closeForm() {
  opened.value = false;
  names.value = "";
  badLines.value = [];
}

async function refresh(text) {
  await reload();
  say(text);
  emit("changed");
}
const add = () => send(async () => {
  const { added, errors } = await api.addStudents(props.id, names.value);
  closeForm();
  badLines.value = errors;
  opened.value = errors.length > 0;
  await refresh(added ? `Добавлено учеников: ${added}.` : "");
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
      <div class="head"><h2>Класс {{ data.name }}: ученики</h2>
        <div v-if="data.students.length" class="row">
          <button v-if="!adding" type="button" class="btn small" @click="openForm">Добавить учеников</button>
          <RouterLink class="btn second small" :to="{ name: 'class_pins', params: { id } }">Напечатать ПИН-коды</RouterLink></div></div>

      <form v-if="adding" class="add-students" @submit.prevent="add">
        <div v-if="badLines.length" class="alert" role="alert">Эти строки не добавлены:
          <div v-for="e in badLines" :key="e">{{ e }}</div></div>
        <div class="field"><label for="names">Фамилия и имя, каждый ученик на новой строке</label>
          <textarea id="names" ref="namesInput" v-model="names" rows="5" placeholder="Например:&#10;Ахметова Алия&#10;Ким Артём" required></textarea>
          <div class="help">ПИН-код для входа сайт придумает сам.</div></div>
        <div class="row"><button class="btn" :disabled="busy">Добавить</button>
          <button v-if="data.students.length" type="button" class="btn second" @click="closeForm">Отмена</button></div>
      </form>

      <div v-if="data.students.length" class="scroll"><table>
        <thead>
          <tr v-if="data.tasks.length"><td colspan="2"></td>
            <th :colspan="data.tasks.length" class="num group">Работы на оценивание</th><td></td></tr>
          <tr><th>Ученик</th><th>ПИН-код для входа</th><th v-for="t in data.tasks" :key="t.id" class="num">{{ t.name }}<br>
            <span class="muted small-text">из {{ t.max_score }}{{ t.is_archived ? ", в архиве" : "" }}</span></th><td></td></tr></thead>
        <tbody><StudentRow v-for="s in data.students" :key="s.id" :student="s" :class-id="id" :classes="classes"
                           :tasks="data.tasks" :columns="data.tasks.length + 3" @changed="refresh" /></tbody></table></div>
    </section>
    <ClassTeachers :school-class="data" @changed="refresh" @left="left" />
    <button type="button" class="btn second small" :disabled="busy" @click="toArchive">Убрать класс {{ data.name }} в архив</button>
  </template>
</template>
