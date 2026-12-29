<script setup>
import { ref, shallowRef, useTemplateRef, watch } from "vue";
import { useRouter } from "vue-router";
import { teacher as api } from "@/api/teacher";
import CodeEditor from "@/components/CodeEditor.vue";
import ErrorBox from "@/components/ErrorBox.vue";
import EventCells from "@/components/EventCells.vue";
import EventSummary from "@/components/EventSummary.vue";
import FormField from "@/components/FormField.vue";
import ProgramOutput from "@/components/ProgramOutput.vue";
import TestResults from "@/components/TestResults.vue";
import { sure } from "@/composables/confirm";
import { dateTime } from "@/composables/format";
import { useForm } from "@/composables/useForm";
import { usePage } from "@/composables/usePage";
import { usePyRunner } from "@/runner/usePyRunner";
import { sayNext } from "@/stores/flash";

const router = useRouter();
const { data, error } = usePage(route => api.work(route.params.id), d => d.student);

// ---------- оценка ----------
const form = ref(null), auto = ref(null);
watch(data, d => {
  form.value = { teacher_score: d.score, comment: d.comment };
  auto.value = { score: d.auto_score, passed: d.passed, total: d.total };
});
const { errors, error: formError, busy: saving, send } = useForm();
function toList(text) {
  sayNext(text);
  router.push({ name: "works" });
}
const save = () => send(async () => {
  await api.review(data.value.id, form.value);
  toList(`Оценка сохранена: ${data.value.student}, ${form.value.teacher_score} из ${data.value.max_score}.`);
});
const giveBack = () => sure("Вернуть работу ученику? Код останется, а текущий балл сохранится в истории сдач.") && send(async () => {
  await api.returnWork(data.value.id);
  toList("Работа возвращена ученику, он может сдать её ещё раз.");
});

// ---------- запуск кода ----------
const editor = useTemplateRef("editor"), runner = usePyRunner();
const stdin = ref(""), status = ref(""), busy = ref(false), note = ref("");
const output = shallowRef(null), results = shallowRef(null);
async function during(action) {
  busy.value = true;
  status.value = "Выполняется…";
  try { await action(); status.value = ""; } catch (e) { status.value = e.message; }
  busy.value = false;
}
const run = () => during(async () => {
  output.value = await runner().run(editor.value.getCode(), stdin.value, true);
});
const recheck = () => during(async () => {
  // Перепроверяется именно сданный код, а не то, что учитель изменил в редакторе.
  const outputs = await runner().runTests(data.value.code, data.value.tests);
  const r = await api.recheck(data.value.id, outputs);
  results.value = r.results;
  auto.value = r;
  note.value = r.changed ? "Результат отличается от того, что был при сдаче. Балл автопроверки обновлён."
    : "Результат совпал с тем, что был при сдаче.";
});
</script>

<template>
  <div class="crumb"><RouterLink :to="{ name: 'works' }">← Проверка работ</RouterLink></div>
  <ErrorBox :text="error" />
  <template v-if="data">
    <h1>{{ data.student }}, {{ data.school_class }}</h1>
    <p class="muted">{{ data.topic }}: {{ data.task }}. Открыл {{ dateTime(data.opened_at) }}, {{
      data.submitted_at ? `сдал ${dateTime(data.submitted_at)}` : "ещё не сдал" }}. Попыток: {{ data.attempts }}.</p>
    <div class="split">
      <div>
        <section class="card theory" v-html="data.statement"></section>
        <section v-if="data.criteria" class="card"><h2>Критерии оценивания</h2><p class="criteria">{{ data.criteria }}</p></section>
        <form v-if="data.submitted_at && data.is_graded" class="card" @submit.prevent="save"><h2>Оценка учителя</h2>
          <p>Автопроверка: <b>{{ auto.total ? `${auto.score} из ${data.max_score}, тестов пройдено ${auto.passed} из ${auto.total}` : "нет тестов" }}</b></p>
          <ErrorBox :text="formError" />
          <FormField v-slot="{ id }" label="Балл" :help="`От 1 до ${data.max_score}.`" :errors="errors.teacher_score">
            <input :id="id" v-model="form.teacher_score" type="number" min="1" :max="data.max_score" required></FormField>
          <FormField v-slot="{ id }" label="Комментарий" help="Ученик увидит комментарий вместе с баллом." :errors="errors.comment">
            <textarea :id="id" v-model="form.comment" rows="4"></textarea></FormField>
          <div class="row between"><button class="btn" :disabled="saving">Сохранить оценку</button>
            <button type="button" class="btn danger small" :disabled="saving" @click="giveBack">Разрешить пересдачу</button></div></form>
      </div>
      <section class="card"><h2>Код ученика</h2>
        <CodeEditor ref="editor" class="big" :code="data.code" label="Код ученика" />
        <div class="field" style="margin-top:1rem"><label for="stdin">Ввод для запуска</label>
          <textarea id="stdin" v-model="stdin" class="mono" rows="2"></textarea></div>
        <div class="row"><button type="button" class="btn second" :disabled="busy" @click="run">Запустить</button>
          <button v-if="data.submitted_at" type="button" class="btn second" :disabled="busy" @click="recheck">Перепроверить тестами</button>
          <span class="status" role="status">{{ status }}</span></div>
        <p class="muted" style="margin:.5rem 0 0">{{ note }}</p>
        <ProgramOutput :result="output" /><TestResults :results="results" /></section>
    </div>
    <section v-if="data.history.length > 1 || (data.history.length && !data.submitted_at)" class="card"><h2>История сдач</h2>
      <details v-for="a in data.history" :key="a.number" class="test">
        <summary>Попытка {{ a.number }}, {{ dateTime(a.submitted_at) }}: тестов {{ a.passed }} из {{ a.total }}<template
          v-if="data.is_graded && a.score != null">, балл {{ a.score }} из {{ a.max_score }}{{ a.checked ? " (учитель)" : " (автопроверка)" }}</template></summary>
        <template v-if="a.comment"><div class="label">Комментарий учителя</div><p class="criteria">{{ a.comment }}</p></template>
        <div class="label">Код</div><pre>{{ a.code || "(пусто)" }}</pre>
      </details></section>
    <section class="card"><h2>Действия во время решения</h2><EventSummary :summary="data.summary" />
      <div v-if="data.events.length" class="scroll"><table>
        <thead><tr><th>Время</th><th>Действие</th><th>Длительность</th><th>Текст</th></tr></thead>
        <tbody><tr v-for="e in data.events" :key="e.id"><EventCells :event="e" /></tr></tbody></table></div>
      <p v-else class="muted">Копирований, вставок и уходов не было.</p></section>
  </template>
</template>
