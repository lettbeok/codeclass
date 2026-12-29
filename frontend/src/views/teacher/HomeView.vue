<script setup>
/* Первая вкладка учителя: сверху кнопки классов, под ними ученики выбранного класса. */
import { computed, nextTick, ref, useTemplateRef, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { teacher as api } from "@/api/teacher";
import ClassPanel from "@/components/ClassPanel.vue";
import ErrorBox from "@/components/ErrorBox.vue";
import { useForm } from "@/composables/useForm";
import { usePage } from "@/composables/usePage";
import { say } from "@/stores/flash";

const LAST = "teacher-class";       // класс, с которым работали в прошлый раз
const route = useRoute(), router = useRouter();
const { data, error, reload } = usePage(api.home, "Выбрать класс");

const selected = computed(() => {
  const classes = data.value?.classes || [];
  const find = id => classes.find(c => c.id === Number(id));
  return (find(route.query.class) || find(localStorage.getItem(LAST)) || classes[0])?.id;
});
watch(selected, id => { if (id) localStorage.setItem(LAST, id); });
const link = id => ({ name: "teacher", query: { class: id } });

const name = ref(""), adding = ref(false), nameInput = useTemplateRef("nameInput");
const { errors, error: formError, busy, send } = useForm();
async function openForm() {
  name.value = formError.value = "";
  adding.value = true;
  await nextTick();
  nameInput.value.focus();
}
const add = () => send(async () => {
  const { id } = await api.addClass(name.value);
  adding.value = false;
  await reload();
  say(`Класс ${name.value} создан. Теперь добавьте учеников.`);
  router.push(link(id));
});
async function removed() {
  localStorage.removeItem(LAST);
  await reload();                     // сначала список без этого класса, иначе страница снова его откроет
  await router.replace({ name: "teacher" });
}
</script>

<template>
  <div class="head"><h1>Выбрать класс</h1><RouterLink class="btn second" :to="{ name: 'archive' }">Архив</RouterLink></div>
  <ErrorBox :text="error" />
  <template v-if="data">
    <p v-if="!data.classes.length && !adding" class="muted">У вас пока нет классов. Создайте новый или попросите коллегу открыть вам доступ к своему.</p>
    <nav class="row class-list" aria-label="Классы">
      <RouterLink v-for="c in data.classes" :key="c.id" :to="link(c.id)" class="btn" :class="{ second: c.id !== selected }"
                  :aria-current="c.id === selected ? 'true' : null" @click="say('')">{{ c.name }}</RouterLink>
      <button v-if="!adding" type="button" class="btn plain" @click="openForm">+ Новый класс</button>
    </nav>
    <form v-if="adding" class="card" @submit.prevent="add" @keydown.esc="adding = false">
      <label class="label" for="name">Название нового класса</label>
      <div class="row"><input id="name" ref="nameInput" v-model="name" style="width:12rem" maxlength="20" placeholder="Например, 7 А" required>
        <button class="btn" :disabled="busy">Создать</button>
        <button type="button" class="btn second" @click="adding = false">Отмена</button></div>
      <div v-if="formError" class="error" role="alert">{{ errors.name?.join(" ") || formError }}</div>
    </form>
    <ClassPanel v-if="selected" :id="selected" :key="selected" :classes="data.classes" @changed="reload" @removed="removed" />
  </template>
</template>
