<script setup>
/* Теория. Примеры на Python превращаются в маленькие редакторы с кнопкой «Запустить».
   HTML приходит с сервера, писать его могут только учителя. */
import { onMounted, shallowRef, useTemplateRef } from "vue";
import CodeSnippet from "./CodeSnippet.vue";
import { usePyRunner } from "@/runner/usePyRunner";

defineOptions({ inheritAttrs: false });
defineProps({ html: String });
const root = useTemplateRef("root");
const snippets = shallowRef([]);
const runner = usePyRunner();       // один на все примеры страницы

onMounted(() => {
  snippets.value = [...root.value.querySelectorAll("pre > code.language-python")].map(code => {
    const box = document.createElement("div");
    box.className = "snippet";
    code.parentElement.replaceWith(box);
    return { box, code: code.textContent.replace(/\n$/, "") };
  });
});
</script>

<template>
  <div ref="root" v-bind="$attrs" v-html="html"></div>
  <Teleport v-for="(s, i) in snippets" :key="i" :to="s.box"><CodeSnippet :code="s.code" :runner="runner" /></Teleport>
</template>
