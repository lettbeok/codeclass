<script setup>
import { teacher as api } from "@/api/teacher";
import ErrorBox from "@/components/ErrorBox.vue";
import { usePage } from "@/composables/usePage";

const { data, error } = usePage(api.topics, "Темы и задачи");
</script>

<template>
  <div class="head"><h1>Темы и задачи</h1><div class="row"><RouterLink class="btn second" :to="{ name: 'archive' }">Архив</RouterLink>
    <RouterLink class="btn" :to="{ name: 'topic_new' }">Добавить тему</RouterLink></div></div>
  <ErrorBox :text="error" />
  <template v-if="data">
    <section v-for="topic in data.topics" :key="topic.id" class="card">
      <div class="row between">
        <h2><RouterLink :to="{ name: 'topic_edit', params: { id: topic.id } }">{{ topic.order }}. {{ topic.title }}</RouterLink></h2>
        <span class="row"><span v-if="!topic.is_published" class="tag warn">Скрыта</span>
          <span class="muted">{{ topic.classes.join(", ") || "Все классы" }}</span></span></div>
      <ul class="list">
        <li v-for="t in topic.tasks" :key="t.id">
          <RouterLink :to="{ name: 'task_edit', params: { id: t.id } }">{{ t.title }}</RouterLink>
          <span v-if="t.is_graded" class="tag">На оценивание</span>
          <span v-if="!t.is_published" class="tag warn">Скрыта</span></li>
        <li><RouterLink :to="{ name: 'task_new', params: { topicId: topic.id } }">Добавить задачу</RouterLink></li>
      </ul></section>
    <div v-if="!data.topics.length" class="card"><p class="muted">Тем пока нет.</p></div>
  </template>
</template>
