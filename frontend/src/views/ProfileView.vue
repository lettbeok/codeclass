<script setup>
import { setTitle } from "@/composables/usePage";
import { classes, classLink } from "@/stores/classes";
import { session } from "@/stores/session";

setTitle("Профиль");
</script>

<template>
  <h1>Профиль</h1>
  <dl v-if="session.student" class="card profile">
    <dt>Ученик</dt><dd>{{ session.student.name }}</dd>
    <dt>Класс</dt><dd>{{ session.student.school_class }}</dd>
  </dl>
  <dl v-else-if="session.teacher" class="card profile">
    <dt>Учитель</dt><dd>{{ session.teacher.name }}</dd>
    <dt>Логин</dt><dd>{{ session.teacher.username }}</dd>
    <dt>Классы</dt><dd class="row">
      <RouterLink v-for="c in classes.items" :key="c.id" :to="classLink(c.id)">{{ c.name }}</RouterLink>
      <span v-if="classes.loaded && !classes.items.length" class="muted">пока нет</span></dd>
  </dl>
</template>
