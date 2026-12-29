<script setup>
/* Состояние задачи в списках ученика. */
defineProps({ task: Object });
</script>

<template>
  <template v-if="task.work && task.is_graded">
    <template v-if="task.work.submitted_at">
      <span v-if="task.work.score == null" class="tag">Сдано</span>
      <span v-else class="tag ok">{{ task.work.score }} из {{ task.work.max_score }}</span>
      {{ " " }}<span v-if="!task.work.checked" class="tag">ждёт учителя</span>
    </template>
    <span v-else class="tag warn">Не сдано</span>
  </template>
  <template v-else-if="task.work">
    <span v-if="task.work.is_solved" class="tag ok">Решено</span>
    <span v-else-if="task.work.submitted_at" class="tag bad">Пройдено {{ task.work.passed }} из {{ task.work.total }}</span>
    <span v-else class="tag warn">Начато</span>
  </template>
</template>
