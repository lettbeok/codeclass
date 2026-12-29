<script setup>
import { teacher as api } from "@/api/teacher";
import ErrorBox from "@/components/ErrorBox.vue";
import { dateTime } from "@/composables/format";
import { useForm } from "@/composables/useForm";
import { usePage } from "@/composables/usePage";
import { say } from "@/stores/flash";

const { data, error, reload } = usePage(api.archive, "Архив");
const { error: formError, busy, send } = useForm();
const restore = (action, id, text) => send(async () => {
  await action(id);
  say(text);
  await reload();
});
</script>

<template>
  <div class="crumb"><RouterLink :to="{ name: 'topics' }">← Темы и задачи</RouterLink></div>
  <h1>Архив</h1>
  <p class="muted">Ученики не видят эти темы и задачи. Сданные работы и баллы сохранены.</p>
  <ErrorBox :text="error || formError" />
  <template v-if="data">
    <section v-if="data.topics.length" class="card"><h2>Темы</h2><ul class="list">
      <li v-for="t in data.topics" :key="t.id" class="row between">
        <span>{{ t.name }} <span class="muted small-text">задач: {{ t.tasks }}, в архиве с {{ dateTime(t.archived_at) }}</span></span>
        <button type="button" class="btn second small" :disabled="busy" :aria-label="`Вернуть тему: ${t.name}`"
                @click="restore(api.restoreTopic, t.id, 'Тема возвращена вместе с задачами.')">Вернуть</button></li></ul></section>
    <section v-if="data.tasks.length" class="card"><h2>Задачи</h2><ul class="list">
      <li v-for="t in data.tasks" :key="t.id" class="row between">
        <span>{{ t.name }} <span class="muted small-text">{{ t.topic }}, в архиве с {{ dateTime(t.archived_at) }}</span></span>
        <button type="button" class="btn second small" :disabled="busy" :aria-label="`Вернуть задачу: ${t.name}`"
                @click="restore(api.restoreTask, t.id, 'Задача возвращена.')">Вернуть</button></li></ul></section>
    <div v-if="!data.topics.length && !data.tasks.length" class="card"><p class="muted">Архив пуст.</p></div>
  </template>
</template>
