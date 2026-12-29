<script setup>
import { student as api } from "@/api/student";
import ErrorBox from "@/components/ErrorBox.vue";
import { dateTime } from "@/composables/format";
import { usePage } from "@/composables/usePage";

const { data, error } = usePage(api.scores, "Мои баллы");
</script>

<template>
  <h1>Мои баллы</h1>
  <ErrorBox :text="error" />
  <template v-if="data">
    <section v-for="w in data.works" :key="w.id" class="card">
      <div class="row between">
        <div><h2><RouterLink v-if="w.can_open" :to="{ name: 'task', params: { id: w.task.id } }">{{ w.task.name }}</RouterLink>
          <template v-else>{{ w.task.name }}</template></h2>
          <p class="muted">{{ w.topic }}. Сдано {{ dateTime(w.submitted_at) }}</p></div>
        <div><div v-if="w.score != null" class="score">{{ w.score }} из {{ w.max_score }}</div>
          <span class="tag" :class="{ ok: w.checked }">{{ w.checked ? "Проверено учителем" : "Ждёт проверки учителя" }}</span></div>
      </div>
      <template v-if="w.comment"><div class="label">Комментарий учителя</div><p class="criteria">{{ w.comment }}</p></template>
    </section>
    <div v-if="!data.works.length" class="card">
      <p class="muted">Здесь появятся баллы, когда вы сдадите первую работу на оценивание.</p></div>
  </template>
</template>
