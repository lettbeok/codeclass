<script setup>
import { indentWithTab } from "@codemirror/commands";
import { python } from "@codemirror/lang-python";
import { indentUnit } from "@codemirror/language";
import { EditorState } from "@codemirror/state";
import { EditorView, keymap } from "@codemirror/view";
import { basicSetup } from "codemirror";
import { onBeforeUnmount, onMounted, useTemplateRef } from "vue";

const props = defineProps({
  code: { type: String, default: "" },          // начальный текст; дальше им владеет редактор
  readOnly: Boolean,
  label: { type: String, default: "Код программы" },
});
const emit = defineEmits(["change"]);
const box = useTemplateRef("box");
let view;

onMounted(() => {
  view = new EditorView({
    parent: box.value,
    state: EditorState.create({ doc: props.code, extensions: [
      basicSetup, keymap.of([indentWithTab]), indentUnit.of("    "), python(),
      EditorState.readOnly.of(props.readOnly),
      EditorView.contentAttributes.of({ "aria-label": props.label }),
      EditorView.updateListener.of(u => { if (u.docChanged) emit("change"); }),
    ] }),
  });
});
onBeforeUnmount(() => view.destroy());

defineExpose({
  getCode: () => view.state.doc.toString(),
  setCode: text => view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: text } }),
});
</script>

<template><div ref="box" class="editor"></div></template>
