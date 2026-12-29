<script setup>
import { onBeforeUnmount, watch } from "vue";
import { student as api } from "@/api/student";
import ErrorBox from "@/components/ErrorBox.vue";
import MonitorNotice from "@/components/MonitorNotice.vue";
import TheoryText from "@/components/TheoryText.vue";
import WorkTag from "@/components/WorkTag.vue";
import { startMonitor } from "@/composables/monitor";
import { usePage } from "@/composables/usePage";
import { session } from "@/stores/session";

const { data, error } = usePage(route => api.topic(route.params.id), d => d.title);

let monitor;
watch(data, d => {
  if (d && !d.preview && session.student) monitor ||= startMonitor({ student: session.student.id, topic: d.id });
});
onBeforeUnmount(() => monitor?.stop());
</script>

<template>
  <ErrorBox :text="error" />
  <template v-if="data">
    <div class="crumb">
      <RouterLink v-if="data.preview" :to="{ name: 'topic_edit', params: { id: data.id } }">← Вернуться к редактированию</RouterLink>
      <RouterLink v-else :to="{ name: 'home' }">← Все темы</RouterLink>
    </div>
    <h1>{{ data.title }}</h1>
    <MonitorNotice v-if="!data.preview" />
    <article class="card">
      <TheoryText v-if="data.content" class="theory" :html="data.content" />
      <p v-else class="muted">Теории пока нет.</p>
    </article>
    <section v-if="data.tasks.length" class="card"><h2>Задачи</h2><ul class="list">
      <li v-for="t in data.tasks" :key="t.id">
        <RouterLink :to="{ name: 'task', params: { id: t.id } }">{{ t.title }}</RouterLink>
        <span v-if="t.is_graded" class="tag">На оценивание</span>
        <span v-if="data.preview && !t.is_published" class="tag warn">Скрыта</span>
        <span class="end"><WorkTag :task="t" /></span>
      </li>
    </ul></section>
  </template>
</template>
