<script setup>
/* Выбор класса в шапке учителя и окно «Новый класс». */
import { onBeforeUnmount } from "vue";
import { useRouter } from "vue-router";
import DropMenu from "./DropMenu.vue";
import NewClass from "./NewClass.vue";
import { classes, classLink, currentClass, forgetClasses, loadClasses } from "@/stores/classes";
import { say } from "@/stores/flash";

const router = useRouter();
loadClasses();
onBeforeUnmount(forgetClasses);

async function created(id) {
  classes.adding = false;
  say("");
  await loadClasses();
  router.push(classLink(id));
}
</script>

<template>
  <!-- При открытии список обновляется: коллега мог открыть доступ к своему классу. -->
  <DropMenu title="Класс" :label="currentClass?.name || 'Выбрать класс'" @open="loadClasses">
    <p v-if="classes.error" class="error">{{ classes.error }}</p>
    <p v-else-if="classes.loaded && !classes.items.length" class="muted">Классов пока нет</p>
    <div v-if="classes.items.length" class="menu-classes">
      <RouterLink v-for="c in classes.items" :key="c.id" :to="classLink(c.id)" :class="{ on: c.id === currentClass.id }"
                  :aria-current="c.id === currentClass.id ? 'true' : null" @click="say('')">{{ c.name }}</RouterLink></div>
    <button v-if="classes.loaded" type="button" class="menu-new" @click="classes.adding = true">+ Новый класс</button>
  </DropMenu>
  <Teleport to="body">
    <NewClass v-if="classes.adding" :grades="classes.grades" :letters="classes.letters" :classes="classes.items"
              @created="created" @close="classes.adding = false" />
  </Teleport>
</template>
