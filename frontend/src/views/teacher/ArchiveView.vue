<script setup>
/* Классы, ученики, темы и задачи, которые убрали в архив. */
import { computed } from "vue";
import { teacher as api } from "@/api/teacher";
import ErrorBox from "@/components/ErrorBox.vue";
import { dateTime } from "@/composables/format";
import { useForm } from "@/composables/useForm";
import { usePage } from "@/composables/usePage";
import { say } from "@/stores/flash";

const { data, error, reload } = usePage(api.archive, "Архив");
const { error: formError, busy, send } = useForm();

const GROUPS = [
  { key: "classes", title: "Классы", restore: api.restoreClass, about: c => `учеников: ${c.students}` },
  { key: "students", title: "Ученики", restore: api.restoreStudent, about: s => s.school_class },
  { key: "topics", title: "Темы", restore: api.restoreTopic, about: t => `задач: ${t.tasks}` },
  { key: "tasks", title: "Задачи", restore: api.restoreTask, about: t => t.topic },
];
const groups = computed(() => GROUPS.filter(g => data.value[g.key].length));
const restore = (group, item) => send(async () => {
  say("");
  await group.restore(item.id);
  say(`Возвращено из архива: ${item.name}.`);
  await reload();
});
</script>

<template>
  <h1>Архив</h1>
  <p class="muted">Ученики из архива не могут войти, а темы и задачи им не видны. Работы и баллы сохранены: они есть в
    <RouterLink :to="{ name: 'works', query: { show: 'all' } }">списке всех работ</RouterLink>.</p>
  <ErrorBox :text="error || formError" />
  <template v-if="data">
    <section v-for="g in groups" :key="g.key" class="card"><h2>{{ g.title }}</h2><ul class="list">
      <li v-for="item in data[g.key]" :key="item.id" class="row between">
        <span>{{ item.name }} <span class="muted small-text">{{ g.about(item) }}, в архиве с {{ dateTime(item.archived_at) }}</span></span>
        <button type="button" class="btn second small" :disabled="busy" :aria-label="`Вернуть из архива: ${item.name}`"
                @click="restore(g, item)">Вернуть</button></li></ul></section>
    <div v-if="!groups.length" class="card"><p class="muted">Архив пуст.</p></div>
  </template>
</template>
