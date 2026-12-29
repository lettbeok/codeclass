<script setup>
import { ref, shallowRef, useTemplateRef } from "vue";
import CodeEditor from "./CodeEditor.vue";
import ProgramOutput from "./ProgramOutput.vue";

const props = defineProps({ code: String, runner: Function });
const editor = useTemplateRef("editor");
const needsInput = /\binput\s*\(/.test(props.code);
const stdin = ref(""), busy = ref(false), result = shallowRef(null);

async function run() {
  busy.value = true;
  result.value = await props.runner().run(editor.value.getCode(), stdin.value, true);
  busy.value = false;
}
</script>

<template>
  <CodeEditor ref="editor" :code="code" label="Пример кода" />
  <div class="bar">
    <label v-if="needsInput" class="stdin">Ввод, каждое значение на своей строке
      <textarea v-model="stdin" class="mono" rows="2"></textarea></label>
    <button type="button" class="btn small" :disabled="busy" @click="run">{{ busy ? "Выполняется…" : "Запустить" }}</button>
  </div>
  <ProgramOutput :result="result" />
</template>
