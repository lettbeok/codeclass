<script setup>
import { ref, watch } from "vue";
import { useRouter } from "vue-router";
import { teacher as api } from "@/api/teacher";
import ErrorBox from "@/components/ErrorBox.vue";
import FormField from "@/components/FormField.vue";
import { sure } from "@/composables/confirm";
import { useForm } from "@/composables/useForm";
import { usePage } from "@/composables/usePage";
import { say, sayNext } from "@/stores/flash";

const EXAMPLE = `## Заголовок
**жирный текст**
- пункт списка
\`print()\` внутри строки

\`\`\`python
print("Этот пример ученик сможет запустить")
\`\`\``;

const router = useRouter();
const { data, error, reload } = usePage(route => api.topic(route.params.id), d => d.topic.title || "Новая тема");
const form = ref(null);
watch(data, d => { form.value = { ...d.topic, classes: [...d.topic.classes] }; });
const { errors, error: formError, busy, send } = useForm();

const save = () => send(async () => {
  const { id } = await api.saveTopic(form.value.id, form.value);
  if (form.value.id) {
    say("Тема сохранена.");
    await reload();
  } else {
    sayNext("Тема сохранена.");
    router.replace({ name: "topic_edit", params: { id } });
  }
});
const toArchive = () => sure("Убрать тему в архив? Ученики перестанут видеть её и её задачи. Работы и баллы сохранятся.") && send(async () => {
  await api.archiveTopic(form.value.id);
  sayNext("Тема убрана в архив.");
  router.push({ name: "topics" });
});
</script>

<template>
  <div class="crumb"><RouterLink :to="{ name: 'topics' }">← Темы и задачи</RouterLink></div>
  <ErrorBox :text="error" />
  <template v-if="form">
    <div class="head"><h1>{{ data.topic.title || "Новая тема" }}</h1>
      <RouterLink v-if="form.id" class="btn second" :to="{ name: 'topic', params: { id: form.id } }">Посмотреть как ученик</RouterLink></div>
    <form class="card" @submit.prevent="save">
      <ErrorBox :text="formError" />
      <FormField v-slot="{ id }" label="Название темы" :errors="errors.title">
        <input :id="id" v-model="form.title" maxlength="150" required></FormField>
      <FormField v-slot="{ id }" label="Номер по порядку" :errors="errors.order">
        <input :id="id" v-model="form.order" type="number" min="0" required></FormField>
      <FormField v-slot="{ id }" label="Теория" :errors="errors.content">
        <textarea :id="id" v-model="form.content" class="mono" rows="22"></textarea></FormField>
      <details class="field"><summary>Как оформить текст</summary><pre class="mono" style="margin-top:.5rem">{{ EXAMPLE }}</pre></details>
      <div class="field"><span class="label">Кому видна тема</span>
        <div class="checks"><div v-for="c in data.classes" :key="c.id">
          <label><input v-model="form.classes" type="checkbox" :value="c.id"> {{ c.name }}</label></div></div>
        <div class="help">Если ничего не отмечено, тему видят все классы.</div></div>
      <div class="field"><label><input v-model="form.is_published" type="checkbox"> Показывать ученикам</label></div>
      <button class="btn" :disabled="busy">Сохранить тему</button>
    </form>
    <template v-if="form.id">
      <section class="card"><h2>Задачи</h2><ul class="list">
        <li v-for="t in data.tasks" :key="t.id">
          <RouterLink :to="{ name: 'task_edit', params: { id: t.id } }">{{ t.title }}</RouterLink>
          <span v-if="t.is_graded" class="tag">На оценивание</span></li>
        <li><RouterLink :to="{ name: 'task_new', params: { topicId: form.id } }">Добавить задачу</RouterLink></li></ul></section>
      <button type="button" class="btn second small" :disabled="busy" @click="toArchive">Убрать тему в архив</button>
    </template>
  </template>
</template>
