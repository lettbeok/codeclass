<script setup>
/* Кнопка, под которой открывается меню: в шапке и в форме входа (class="drop-field"). Закрывается после выбора, по Esc и щелчку мимо. */
import { onBeforeUnmount, onMounted, ref, useId, useTemplateRef } from "vue";

defineProps({ label: String, title: String });
const emit = defineEmits(["open"]);
const open = ref(false), id = useId();
const root = useTemplateRef("root"), button = useTemplateRef("button");

function toggle() {
  open.value = !open.value;
  if (open.value) emit("open");
}
function escape() {
  if (!open.value) return;
  open.value = false;
  button.value.focus();
}
const outside = target => target && !root.value.contains(target);
const onPress = e => { if (outside(e.target)) open.value = false; };
onMounted(() => document.addEventListener("pointerdown", onPress));
onBeforeUnmount(() => document.removeEventListener("pointerdown", onPress));
</script>

<template>
  <div ref="root" class="drop" @keydown.esc="escape" @focusout="e => { if (outside(e.relatedTarget)) open = false; }">
    <button ref="button" type="button" class="drop-button" :aria-expanded="open" :aria-controls="id"
            :aria-label="`${title}: ${label}`" @click="toggle"><span>{{ label }}</span></button>
    <div v-show="open" :id="id" class="menu" role="group" :aria-label="title" @click="open = false"><slot /></div>
  </div>
</template>
