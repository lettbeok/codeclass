<script setup>
/* Первая страница учителя: выбранный класс. Другой класс выбирают в шапке, см. ClassMenu. */
import { watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import ClassPanel from "@/components/ClassPanel.vue";
import ErrorBox from "@/components/ErrorBox.vue";
import { setTitle } from "@/composables/usePage";
import { chooseClass, classes, currentClass, loadClasses } from "@/stores/classes";

const route = useRoute(), router = useRouter();
setTitle("Классы");
watch(() => [route.query.class, classes.items], ([id, items]) => {
  if (items.some(c => c.id === Number(id))) chooseClass(Number(id));
}, { immediate: true });

async function removed() {
  await loadClasses();                // сначала список без этого класса, иначе страница снова его откроет
  await router.replace({ name: "teacher" });
}
</script>

<template>
  <div class="compact">
    <div class="head"><h1>{{ currentClass ? `Класс ${currentClass.name}` : "Классы" }}</h1>
      <RouterLink class="btn plain small" :to="{ name: 'archive' }">Архив</RouterLink></div>
    <ErrorBox :text="classes.error" />
    <div v-if="classes.loaded && !currentClass" class="card">
      <p>У вас пока нет классов. Создайте новый или попросите коллегу открыть вам доступ к своему.</p>
      <button type="button" class="btn small" @click="classes.adding = true">+ Новый класс</button></div>
    <ClassPanel v-if="currentClass" :id="currentClass.id" :key="currentClass.id" :classes="classes.items"
                @changed="loadClasses" @removed="removed" />
  </div>
</template>
