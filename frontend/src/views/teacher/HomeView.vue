<script setup>
/* Первая вкладка учителя: сверху кнопки классов, под ними ученики выбранного класса. */
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { teacher as api } from "@/api/teacher";
import ClassPanel from "@/components/ClassPanel.vue";
import ErrorBox from "@/components/ErrorBox.vue";
import NewClass from "@/components/NewClass.vue";
import { usePage } from "@/composables/usePage";
import { say } from "@/stores/flash";

const LAST = "teacher-class";       // класс, с которым работали в прошлый раз
const route = useRoute(), router = useRouter();
const { data, error, reload } = usePage(api.home, "Классы");

const selected = computed(() => {
  const classes = data.value?.classes || [];
  const find = id => classes.find(c => c.id === Number(id));
  return (find(route.query.class) || find(localStorage.getItem(LAST)) || classes[0])?.id;
});
watch(selected, id => { if (id) localStorage.setItem(LAST, id); });
const link = id => ({ name: "teacher", query: { class: id } });

const adding = ref(false);
async function created(id) {
  adding.value = false;
  say("");
  await reload();
  router.push(link(id));
}
async function removed() {
  localStorage.removeItem(LAST);
  await reload();                     // сначала список без этого класса, иначе страница снова его откроет
  await router.replace({ name: "teacher" });
}
</script>

<template>
  <div class="head"><h1>Классы</h1><RouterLink class="btn plain small" :to="{ name: 'archive' }">Архив</RouterLink></div>
  <ErrorBox :text="error" />
  <div v-if="data" class="compact">
    <p v-if="!data.classes.length" class="muted">У вас пока нет классов. Создайте новый или попросите коллегу открыть вам доступ к своему.</p>
    <nav class="row class-list" aria-label="Классы">
      <RouterLink v-for="c in data.classes" :key="c.id" :to="link(c.id)" class="btn small" :class="{ second: c.id !== selected }"
                  :aria-current="c.id === selected ? 'true' : null" @click="say('')">{{ c.name }}</RouterLink>
      <button type="button" class="btn plain small" @click="adding = true">+ Новый класс</button>
    </nav>
    <NewClass v-if="adding" :grades="data.grades" :letters="data.letters" :classes="data.classes"
              @created="created" @close="adding = false" />
    <ClassPanel v-if="selected" :id="selected" :key="selected" :classes="data.classes" @changed="reload" @removed="removed" />
  </div>
</template>
