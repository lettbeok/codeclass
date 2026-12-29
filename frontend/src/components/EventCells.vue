<script setup>
import { dateTimeSeconds } from "@/composables/format";

defineProps({ event: Object });
</script>

<template>
  <td>{{ dateTimeSeconds(event.started_at) }}</td>
  <td><span class="tag" :class="{ bad: event.is_suspicious, warn: event.is_away }">{{ event.kind_label }}</span></td>
  <td>{{ event.is_away ? event.duration_text : "" }}</td>
  <td><template v-if="!event.is_away">
    <div class="small-text muted">Символов: {{ event.length }}<template v-if="event.kind === 'paste'">.
      {{ event.from_site ? "Скопировано на этом сайте" : "Вставлено извне" }}</template></div>
    <pre class="event-text">{{ event.text }}</pre>
  </template></td>
</template>
