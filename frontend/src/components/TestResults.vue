<script setup>
import { computed } from "vue";

const props = defineProps({ results: Array });
const passed = computed(() => props.results?.filter(r => r.ok).length);
</script>

<template>
  <div v-if="results" aria-live="polite">
    <p v-if="!results.length" class="muted">У этой задачи нет тестов.</p>
    <template v-else>
      <p class="result-head">Пройдено тестов: {{ passed }} из {{ results.length }}</p>
      <details v-for="r in results" :key="r.number" class="test" :class="r.ok ? 'ok' : 'bad'" :open="r.shown && !r.ok">
        <summary>Тест {{ r.number }}: {{ r.ok ? "верно" : "неверно" }}{{ r.hidden ? " (скрытый)" : "" }}</summary>
        <p v-if="!r.shown" class="muted">Данные этого теста не показываются.</p>
        <template v-else>
          <template v-if="r.stdin"><div class="label">Входные данные</div><pre>{{ r.stdin }}</pre></template>
          <div class="label">Должно получиться</div><pre>{{ r.expected || "(пусто)" }}</pre>
          <div class="label">Ваша программа вывела</div><pre>{{ r.out || "(пусто)" }}</pre>
          <template v-if="r.error"><div class="label">Ошибка</div><pre class="err">{{ r.error }}</pre></template>
        </template>
      </details>
    </template>
  </div>
</template>
