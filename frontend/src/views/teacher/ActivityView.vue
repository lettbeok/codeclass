<script setup>
import { ref, watchEffect } from "vue";
import { useRoute, useRouter } from "vue-router";
import { teacher as api } from "@/api/teacher";
import ErrorBox from "@/components/ErrorBox.vue";
import EventCells from "@/components/EventCells.vue";
import EventSummary from "@/components/EventSummary.vue";
import PagerLinks from "@/components/PagerLinks.vue";
import SelectFilter from "@/components/SelectFilter.vue";
import { usePage } from "@/composables/usePage";

const KINDS = [{ id: "paste", name: "Вставка" }, { id: "copy", name: "Копирование" }, { id: "away", name: "Уход со страницы" }];
const route = useRoute(), router = useRouter();
const { data, error } = usePage(r => api.activity(r.query), "Журнал действий");
const classId = ref(""), studentId = ref(""), kind = ref("");
watchEffect(() => {          // в том числе после кнопки «Назад»
  classId.value = route.query.class || "";
  studentId.value = route.query.student || "";
  kind.value = route.query.kind || "";
});
const apply = () => router.push({ query: {
  class: classId.value || undefined, student: studentId.value || undefined, kind: kind.value || undefined } });
function classChanged() {
  studentId.value = "";
  apply();
}
</script>

<template>
  <h1>Журнал действий</h1>
  <ErrorBox :text="error" />
  <template v-if="data">
    <form class="card row end" @submit.prevent="apply">
      <SelectFilter v-model="classId" label="Класс" empty="Все классы" :options="data.classes" @update:model-value="classChanged" />
      <SelectFilter v-if="route.query.class" v-model="studentId" label="Ученик" empty="Все ученики" :options="data.students" />
      <SelectFilter v-model="kind" label="Действие" empty="Все действия" :options="KINDS" />
      <button class="btn">Показать</button></form>
    <div class="card"><EventSummary :summary="data.summary" />
      <div class="scroll"><table>
        <thead><tr><th>Ученик</th><th>Где</th><th>Время</th><th>Действие</th><th>Длительность</th><th>Текст</th></tr></thead>
        <tbody>
          <tr v-for="e in data.page.items" :key="e.id">
            <td>{{ e.student }}<br><span class="muted">{{ e.school_class }}</span></td>
            <td>{{ e.place }}<template v-if="e.is_theory"><br><span class="muted">теория</span></template></td>
            <EventCells :event="e" /></tr>
          <tr v-if="!data.page.items.length"><td colspan="6" class="muted">Записей пока нет.</td></tr>
        </tbody></table></div>
      <PagerLinks :page="data.page" /></div>
  </template>
</template>
