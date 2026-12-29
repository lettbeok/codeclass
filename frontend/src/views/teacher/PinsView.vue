<script setup>
import { teacher as api } from "@/api/teacher";
import ErrorBox from "@/components/ErrorBox.vue";
import { usePage } from "@/composables/usePage";

const { data, error } = usePage(route => api.schoolClass(route.params.id), d => `ПИН-коды ${d.name}`);
const print = () => window.print();
</script>

<template>
  <ErrorBox :text="error" />
  <template v-if="data">
    <div class="head noprint"><div>
      <div class="crumb"><RouterLink :to="{ name: 'class', params: { id: data.id } }">← {{ data.name }}</RouterLink></div>
      <h1>ПИН-коды</h1><p class="muted">Распечатайте, разрежьте и раздайте ученикам.</p></div>
      <button type="button" class="btn" @click="print">Напечатать</button></div>
    <div class="card pins"><div v-for="s in data.students" :key="s.id">{{ s.name }}<br>
      <span class="muted">{{ data.name }}</span><br><b>{{ s.pin }}</b></div></div>
  </template>
</template>
