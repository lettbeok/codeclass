<script setup>
defineProps({ summary: Object });
</script>

<template>
  <div class="facts">
    <div><b>{{ summary.copies }}</b>копирований</div>
    <div><b>{{ summary.pastes }}</b>вставок</div>
    <div><b>{{ summary.outside }}</b>вставок извне</div>
    <div><b>{{ summary.aways }}</b>уходов в другую вкладку или окно</div>
    <div><b>{{ Math.round(summary.away_time || 0) }} с</b>всего вне страницы</div>
  </div>
</template>
