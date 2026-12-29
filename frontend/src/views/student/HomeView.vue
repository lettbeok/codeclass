<script setup>
import { student as api } from "@/api/student";
import ErrorBox from "@/components/ErrorBox.vue";
import WorkTag from "@/components/WorkTag.vue";
import { usePage } from "@/composables/usePage";

const { data, error } = usePage(api.topics, "Темы");
</script>

<template>
  <h1>Темы</h1>
  <ErrorBox :text="error" />
  <template v-if="data">
    <section v-for="topic in data.topics" :key="topic.id" class="card">
      <div class="row between">
        <h2><RouterLink :to="{ name: 'topic', params: { id: topic.id } }">{{ topic.title }}</RouterLink></h2>
        <span v-if="topic.tasks.length" class="muted">Выполнено {{ topic.done }} из {{ topic.tasks.length }}</span>
      </div>
      <ul class="list">
        <li><RouterLink :to="{ name: 'topic', params: { id: topic.id } }">Теория</RouterLink></li>
        <li v-for="t in topic.tasks" :key="t.id">
          <RouterLink :to="{ name: 'task', params: { id: t.id } }">{{ t.title }}</RouterLink>
          <span v-if="t.is_graded" class="tag">На оценивание</span>
          <span class="end"><WorkTag :task="t" /></span>
        </li>
      </ul>
    </section>
    <div v-if="!data.topics.length" class="card"><p class="muted">Учитель пока не открыл ни одной темы.</p></div>
  </template>
</template>
