<script setup>
import { student as api } from "@/api/student";
import ErrorBox from "@/components/ErrorBox.vue";
import MonitorNotice from "@/components/MonitorNotice.vue";
import TaskWorkspace from "@/components/TaskWorkspace.vue";
import { usePage } from "@/composables/usePage";

const { data, error, reload } = usePage(route => api.task(route.params.id), d => d.title);
</script>

<template>
  <ErrorBox :text="error" />
  <template v-if="data">
    <div class="crumb">
      <RouterLink v-if="data.preview" :to="{ name: 'task_edit', params: { id: data.id } }">← Вернуться к редактированию</RouterLink>
      <RouterLink v-else :to="{ name: 'topic', params: { id: data.topic.id } }">← {{ data.topic.name }}</RouterLink>
    </div>
    <div class="row"><h1>{{ data.title }}</h1><span v-if="data.is_graded" class="tag">На оценивание</span></div>
    <div v-if="data.preview" class="notice">Режим просмотра. Решения учителя не сохраняются.</div>
    <MonitorNotice v-else-if="!data.locked" />
    <div class="split">
      <div>
        <section v-if="data.locked" class="card"><h2>Ваш результат</h2>
          <p v-if="data.work.score == null">Работа сдана. Балл поставит учитель.</p>
          <template v-else><div class="score">{{ data.work.score }} из {{ data.work.max_score }}</div>
            <p class="muted">{{ data.work.checked ? "Проверено учителем" : "Предварительный балл, учитель может его изменить" }}</p></template>
          <p v-if="data.work.total">Пройдено тестов: {{ data.work.passed }} из {{ data.work.total }}</p>
          <template v-if="data.work.comment"><div class="label">Комментарий учителя</div><p class="criteria">{{ data.work.comment }}</p></template>
        </section>
        <section class="card theory" v-html="data.statement"></section>
        <section v-if="data.examples.length" class="card"><h2>Примеры</h2>
          <div v-for="(e, i) in data.examples" :key="i" class="example">
            <div><div class="label">Ввод</div><pre>{{ e.stdin || "(пусто)" }}</pre></div>
            <div><div class="label">Вывод</div><pre>{{ e.expected }}</pre></div>
          </div></section>
        <section v-if="data.criteria" class="card"><h2>Критерии оценивания</h2><p class="criteria">{{ data.criteria }}</p></section>
      </div>
      <!-- key: после сдачи рабочая область создаётся заново, уже только для чтения -->
      <TaskWorkspace :key="data.locked" :task="data" @submitted="reload" />
    </div>
  </template>
</template>
