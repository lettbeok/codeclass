<script setup>
import { nextTick, ref, useTemplateRef, watch } from "vue";
import { useRouter } from "vue-router";
import { teacher as api } from "@/api/teacher";
import ErrorBox from "@/components/ErrorBox.vue";
import FormField from "@/components/FormField.vue";
import { sure } from "@/composables/confirm";
import { useForm } from "@/composables/useForm";
import { usePage } from "@/composables/usePage";
import { say, sayNext } from "@/stores/flash";

const SAVED = "Задача сохранена. Нажмите «Посмотреть и проверить», чтобы решить её самому.";
const router = useRouter();
const { data, error, reload } = usePage(
  ({ params }) => params.id ? api.task(params.id) : api.newTask(params.topicId), d => d.task.title || "Новая задача");
const form = ref(null), list = useTemplateRef("list");
const { errors, error: formError, busy, failure, send } = useForm();

let n = 0;        // ключи строк: у новых тестов ещё нет id
const row = test => ({ ...test, key: ++n, delete: false });
watch(data, d => { form.value = { ...d.task, tests: d.task.tests.map(row) }; });
const testErrors = (i, name) => failure.value?.data?.test_errors?.[i]?.[name];

async function addTest() {
  form.value.tests.push(row({ stdin: "", expected: "", is_hidden: false }));
  await nextTick();
  list.value.lastElementChild.querySelector("textarea").focus();
}
const save = () => send(async () => {
  const { id } = await api.saveTask(form.value.id, data.value.topic.id, form.value);
  if (form.value.id) {
    say(SAVED);
    await reload();
    scrollTo({ top: 0 });
  } else {
    sayNext(SAVED);
    router.replace({ name: "task_edit", params: { id } });
  }
});
const toArchive = () => sure("Убрать задачу в архив? Ученики перестанут её видеть. Работы и баллы сохранятся.") && send(async () => {
  await api.archiveTask(form.value.id);
  sayNext("Задача убрана в архив.");
  router.push({ name: "topic_edit", params: { id: data.value.topic.id } });
});
</script>

<template>
  <ErrorBox :text="error" />
  <template v-if="form">
    <div class="crumb"><RouterLink :to="{ name: 'topic_edit', params: { id: data.topic.id } }">← {{ data.topic.name }}</RouterLink></div>
    <div class="head"><h1>{{ data.task.title || "Новая задача" }}</h1>
      <RouterLink v-if="form.id" class="btn second" :to="{ name: 'task', params: { id: form.id } }">Посмотреть и проверить</RouterLink></div>
    <form @submit.prevent="save">
      <div class="card">
        <FormField v-slot="{ id }" label="Название" :errors="errors.title">
          <input :id="id" v-model="form.title" maxlength="150" required></FormField>
        <FormField v-slot="{ id }" label="Вид задания" :errors="errors.kind"
                   help="Упражнение можно проверять сколько угодно раз. Работа на оценивание сдаётся один раз и получает балл.">
          <select :id="id" v-model="form.kind"><option v-for="k in data.kinds" :key="k.id" :value="k.id">{{ k.name }}</option></select></FormField>
        <FormField v-if="form.kind === 'graded'" v-slot="{ id }" label="Максимальный балл" :errors="errors.max_score"
                   help="От 2 до 100. У уже сданных работ шкала не изменится.">
          <input :id="id" v-model="form.max_score" type="number" min="2" max="100" required></FormField>
        <FormField v-slot="{ id }" label="Номер по порядку" :errors="errors.order">
          <input :id="id" v-model="form.order" type="number" min="0" required></FormField>
        <FormField v-slot="{ id }" label="Условие" :errors="errors.statement">
          <textarea :id="id" v-model="form.statement" rows="8" required></textarea></FormField>
        <FormField v-slot="{ id }" label="Начальный код" :errors="errors.starter_code" help="Необязательно. Этот код ученик увидит в редакторе.">
          <textarea :id="id" v-model="form.starter_code" class="mono" rows="5" spellcheck="false"></textarea></FormField>
        <FormField v-slot="{ id }" label="Критерии оценивания" :errors="errors.criteria"
                   help="Для работ на оценивание. Критерии видят ученик и учитель при проверке.">
          <textarea :id="id" v-model="form.criteria" rows="5"></textarea></FormField>
        <div class="field"><label><input v-model="form.is_published" type="checkbox"> Показывать ученикам</label></div>
      </div>
      <div class="card"><h2>Тесты</h2>
        <p class="muted">Программа запускается с входными данными, и её вывод сравнивается с ожидаемым. Открытые тесты ученик видит как примеры, скрытые нет. Подсказки внутри input("…") при проверке не учитываются.</p>
        <div ref="list">
          <div v-for="(t, i) in form.tests" :key="t.key" class="test-row" :class="{ removed: t.delete }">
            <FormField v-slot="{ id }" label="Входные данные" :errors="testErrors(i, 'stdin')">
              <textarea :id="id" v-model="t.stdin" class="mono" rows="3" spellcheck="false"></textarea></FormField>
            <FormField v-slot="{ id }" label="Ожидаемый вывод" :errors="testErrors(i, 'expected')">
              <textarea :id="id" v-model="t.expected" class="mono" rows="3" spellcheck="false"></textarea></FormField>
            <div><label><input v-model="t.is_hidden" type="checkbox"> Скрытый</label><br>
              <label><input v-model="t.delete" type="checkbox"> Удалить</label></div>
          </div>
        </div>
        <button type="button" class="btn second small" @click="addTest">Добавить тест</button></div>
      <ErrorBox :text="formError" />
      <button class="btn" :disabled="busy">Сохранить задачу</button>
    </form>
    <button v-if="form.id" type="button" class="btn second small" style="margin-top:2rem" :disabled="busy" @click="toArchive">Убрать задачу в архив</button>
  </template>
</template>
