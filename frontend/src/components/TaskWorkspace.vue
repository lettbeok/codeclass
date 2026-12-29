<script setup>
/* Правая часть страницы задачи: редактор, запуск, проверка, сдача и сохранение черновика. */
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, useTemplateRef } from "vue";
import CodeEditor from "./CodeEditor.vue";
import ProgramOutput from "./ProgramOutput.vue";
import TestResults from "./TestResults.vue";
import { student as api } from "@/api/student";
import { startMonitor } from "@/composables/monitor";
import { usePyRunner } from "@/runner/usePyRunner";
import { onBeforeLogout, session } from "@/stores/session";

const props = defineProps({ task: Object });
const emit = defineEmits(["submitted"]);
const { task } = props;
const keepsDraft = !task.preview && !task.locked;

const editor = useTemplateRef("editor"), dialog = useTemplateRef("dialog");
const stdin = ref(task.examples[0]?.stdin || "");
const output = shallowRef(null), results = shallowRef(null);
const busy = ref(false), status = ref("Python загружается…"), bad = ref(false), saved = ref(""), sure = ref(false);
const checkLabel = computed(() =>
  task.preview ? "Проверить на всех тестах"
    : !task.is_graded ? "Проверить решение"
      : task.examples.length ? "Проверить на примерах" : "");

function say(text, isBad = false) {
  status.value = text;
  bad.value = isBad;
}
const runner = usePyRunner({ onstate(state) {
  if (state === "failed") say("Python не загрузился. Нужен свежий Chrome или Edge.", true);
  else if (!busy.value) say("");
} });

// ---------- черновик ----------
let dirty = false, done = false, saveTimer, sureTimer;
function changed() {
  if (!keepsDraft || done) return;
  dirty = true;
  saved.value = "Сохранение…";
  clearTimeout(saveTimer);
  saveTimer = setTimeout(save, 1500);
}
async function save() {
  if (!dirty || done) return;
  dirty = false;
  try {
    await api.saveDraft(task.id, editor.value.getCode());
    if (!dirty) saved.value = "Черновик сохранён";
  } catch (e) {
    if (done) return;
    dirty = true;
    saved.value = e.status === 401 ? e.message : "Не сохранено, повторяем…";
    if (e.status !== 401) saveTimer = setTimeout(save, 4000);
  }
}
/** Уход со страницы: отправить черновик сразу, не дожидаясь таймера. */
async function saveNow() {
  clearTimeout(saveTimer);
  if (!dirty || done) return;
  dirty = false;
  await api.saveDraft(task.id, editor.value.getCode(), { keepalive: true }).catch(() => { });
}

// ---------- кнопки ----------
async function during(text, action) {
  busy.value = true;
  say(text);
  try { await action(); say(""); } catch (e) { say(e.message, true); }
  busy.value = false;
}
const run = () => during("Программа выполняется…", async () => {
  output.value = await runner().run(editor.value.getCode(), stdin.value, true);
});
const check = () => during("Проверяем…", async () => {
  // Упражнение сохраняется при каждой проверке. Работа на оценивание проверяется только на примерах.
  const code = editor.value.getCode();
  const tests = task.is_graded && !task.preview ? task.tests.filter(t => !t.hidden) : task.tests;
  const outputs = await runner().runTests(code, tests);
  const response = task.is_graded || task.preview
    ? await api.check(task.id, outputs) : await api.submit(task.id, code, outputs);
  results.value = response.results;
});
function submit() {
  dialog.value.close();
  during("Проверяем и сдаём работу…", async () => {
    const code = editor.value.getCode();
    const outputs = await runner().runTests(code, task.tests);
    clearTimeout(saveTimer);
    try { await api.submit(task.id, code, outputs); }
    catch (e) { if (dirty) saveTimer = setTimeout(save, 1500); throw e; }
    done = true;
    monitor?.stop({ submitted: true });
    emit("submitted");
  });
}
function reset() {
  clearTimeout(sureTimer);
  if (sure.value) editor.value.setCode(task.starter);
  else sureTimer = setTimeout(() => { sure.value = false; }, 4000);
  sure.value = !sure.value;
}

// ---------- учёт действий ----------
let monitor, forget;
onMounted(() => {
  runner();                    // Python загружается заранее, пока ученик читает условие
  if (!keepsDraft) return;
  monitor = startMonitor({ student: session.student?.id, topic: task.topic.id, task: task.id, trackClose: true });
  forget = onBeforeLogout(saveNow);
  addEventListener("pagehide", saveNow);
});
onBeforeUnmount(() => {
  saveNow();
  clearTimeout(sureTimer);
  forget?.();
  removeEventListener("pagehide", saveNow);
  monitor?.stop();
});
</script>

<template>
  <section class="card">
    <div class="row between"><h2>Программа</h2><span class="muted small-text" role="status">{{ saved }}</span></div>
    <CodeEditor ref="editor" class="big" :code="task.code" :read-only="task.locked" @change="changed" />
    <div class="field" style="margin-top:1rem"><label for="stdin">Ввод для запуска</label>
      <textarea id="stdin" v-model="stdin" class="mono" rows="2" spellcheck="false"></textarea>
      <div class="help">Каждый input() читает одну строку.</div></div>
    <div class="row">
      <button type="button" class="btn second" :disabled="busy" @click="run">Запустить</button>
      <template v-if="!task.locked">
        <button v-if="checkLabel" type="button" class="btn" :class="{ second: task.is_graded && !task.preview }"
                :disabled="busy" @click="check">{{ checkLabel }}</button>
        <template v-if="!task.preview">
          <button v-if="task.is_graded" type="button" class="btn" :disabled="busy" @click="dialog.showModal()">Сдать работу</button>
          <button type="button" class="btn danger small" @click="reset">{{ sure ? "Точно стереть код?" : "Начать заново" }}</button>
        </template>
      </template>
      <span class="status" :class="{ bad }" role="status">{{ status }}</span>
    </div>
    <ProgramOutput :result="output" />
    <TestResults :results="results" />
    <dialog ref="dialog"><h2>Сдать работу?</h2><p>После сдачи изменить решение нельзя.</p>
      <div class="row"><button type="button" class="btn" @click="submit">Сдать работу</button>
        <button type="button" class="btn second" @click="dialog.close()">Продолжить решать</button></div></dialog>
  </section>
</template>
