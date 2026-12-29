<script setup>
/* Окно «Новый класс»: цифра, потом буква. Нажатие на букву сразу создаёт класс. */
import { computed, onMounted, ref, useTemplateRef } from "vue";
import ErrorBox from "./ErrorBox.vue";
import { teacher as api } from "@/api/teacher";
import { useForm } from "@/composables/useForm";

const props = defineProps({ grades: Array, letters: Array, classes: Array });
const emit = defineEmits(["created", "close"]);
const dialog = useTemplateRef("dialog"), grade = ref(null);
const { error, busy, send } = useForm();
onMounted(() => dialog.value.showModal());

// У старых классов буквы русские: 7А и 7A на вид одинаковы, поэтому считаем их одним классом.
const latin = name => name.replace(/[АВСЕНК]/g, c => "ABCEHK"["АВСЕНК".indexOf(c)]);
const names = computed(() => new Set(props.classes.map(c => latin(c.name))));
const taken = letter => names.value.has(`${grade.value}${letter}`);

function choose(g) {
  grade.value = g;
  error.value = "";
}
const create = letter => send(async () => emit("created", (await api.addClass(grade.value, letter)).id));
</script>

<template>
  <dialog ref="dialog" class="new-class" aria-labelledby="new-class" @close="emit('close')" @click.self="dialog.close()">
    <div class="body">
      <div class="row between"><h2 id="new-class">Новый класс{{ grade ? `: ${grade}` : "" }}</h2>
        <button type="button" class="btn plain small" aria-label="Закрыть" @click="dialog.close()">✕</button></div>
      <div class="chips" role="group" aria-label="Цифра класса">
        <button v-for="g in grades" :key="g" type="button" :aria-pressed="g === grade" @click="choose(g)">{{ g }}</button></div>
      <div class="chips" role="group" aria-label="Буква класса">
        <button v-for="l in letters" :key="l" type="button" :disabled="!grade || busy || taken(l)"
                :aria-label="grade ? `Создать ${grade}${l}` : l" :title="grade && taken(l) ? 'Такой класс уже есть' : null"
                @click="create(l)">{{ l }}</button></div>
      <p class="muted small-text">{{ grade ? "Нажмите букву, и класс будет создан." : "Выберите цифру, потом букву." }}</p>
      <ErrorBox :text="error" />
    </div>
  </dialog>
</template>
