<script setup>
import { ref, watchEffect } from "vue";
import { useRoute, useRouter } from "vue-router";
import { teacher as api } from "@/api/teacher";
import ErrorBox from "@/components/ErrorBox.vue";
import PagerLinks from "@/components/PagerLinks.vue";
import SelectFilter from "@/components/SelectFilter.vue";
import { dateTime } from "@/composables/format";
import { usePage } from "@/composables/usePage";

const route = useRoute(), router = useRouter();
const { data, error } = usePage(r => api.works(r.query), "Проверка работ");
const classId = ref(""), show = ref("");
watchEffect(() => {          // в том числе после кнопки «Назад»
  classId.value = route.query.class || "";
  show.value = route.query.show || "";
});
const apply = () => router.push({ query: { class: classId.value || undefined, show: show.value || undefined } });
</script>

<template>
  <h1>Проверка работ</h1>
  <ErrorBox :text="error" />
  <template v-if="data">
    <form class="card row end" @submit.prevent="apply">
      <SelectFilter v-model="classId" label="Класс" empty="Все классы" :options="data.classes" />
      <SelectFilter v-model="show" label="Работы" empty="Ждут проверки" :options="[{ id: 'all', name: 'Все, вместе с упражнениями' }]" />
      <button class="btn">Показать</button></form>
    <div class="card scroll"><table>
      <thead><tr><th>Ученик</th><th>Класс</th><th>Задача</th><th>Сдано</th><th>Тесты</th><th>Балл</th></tr></thead>
      <tbody>
        <tr v-for="w in data.page.items" :key="w.id">
          <td><RouterLink :to="{ name: 'work', params: { id: w.id } }">{{ w.student }}</RouterLink>{{ " " }}<span v-if="w.student_archived" class="tag">В архиве</span></td>
          <td>{{ w.school_class }}</td><td>{{ w.task }}</td><td>{{ dateTime(w.submitted_at) }}</td>
          <td>{{ w.total ? `${w.passed} из ${w.total}` : "нет" }}</td>
          <td><span v-if="w.is_graded" class="tag" :class="w.checked ? 'ok' : 'warn'">{{ w.score == null ? "без балла" : `${w.score} из ${w.max_score}` }}</span>
            <template v-else>упражнение</template></td></tr>
        <tr v-if="!data.page.items.length"><td colspan="6" class="muted">Работ нет.</td></tr>
      </tbody></table><PagerLinks :page="data.page" /></div>
  </template>
</template>
