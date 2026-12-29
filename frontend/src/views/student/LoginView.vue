<script setup>
import { computed, nextTick, onMounted, ref, useTemplateRef, watch } from "vue";
import { useRouter } from "vue-router";
import { student as api } from "@/api/student";
import DropMenu from "@/components/DropMenu.vue";
import ErrorBox from "@/components/ErrorBox.vue";
import FormField from "@/components/FormField.vue";
import { useForm } from "@/composables/useForm";
import { setTitle } from "@/composables/usePage";
import { loadSession } from "@/stores/session";

const router = useRouter();
const classes = ref([]), students = ref(null), classId = ref(""), studentId = ref(""), pin = ref("");
const pinInput = useTemplateRef("pinInput"), studentSelect = useTemplateRef("studentSelect");
const className = computed(() => classes.value.find(c => c.id === classId.value)?.name);
const { error, busy, send } = useForm();
setTitle("Вход");

onMounted(async () => {
  try { classes.value = (await api.classes()).classes; } catch (e) { error.value = e.message; }
});
watch(classId, async id => {
  studentId.value = "";
  students.value = null;
  if (!id) return;
  try {
    const list = (await api.studentsOf(id)).students;
    if (id !== classId.value) return;
    students.value = list;
    await nextTick();
    studentSelect.value?.focus();
  } catch (e) { error.value = e.message; }
});

async function login() {
  await send(async () => {
    await api.login(studentId.value, pin.value);
    await loadSession();
    router.push({ name: "home" });
  });
  if (error.value) {
    pin.value = "";
    pinInput.value?.focus();
  }
}
</script>

<template>
  <div class="card"><h1>Вход для ученика</h1>
    <ErrorBox :text="error" />
    <form @submit.prevent="login">
      <div class="field"><div class="label">Класс</div>
        <DropMenu class="drop-field" title="Класс" :label="className || 'Выберите класс'">
          <p v-if="!classes.length" class="muted">Классов пока нет</p>
          <div v-else class="menu-classes">
            <button v-for="c in classes" :key="c.id" type="button" :class="{ on: c.id === classId }"
                    :aria-pressed="c.id === classId" @click="classId = c.id">{{ c.name }}</button></div>
        </DropMenu></div>
      <FormField v-slot="{ id }" label="Фамилия и имя">
        <select :id="id" ref="studentSelect" v-model="studentId" required :disabled="!students?.length">
          <option value="">{{ !students ? "Сначала выберите класс" : students.length ? "Выберите себя" : "В этом классе пока нет учеников" }}</option>
          <option v-for="s in students" :key="s.id" :value="s.id">{{ s.name }}</option>
        </select></FormField>
      <FormField v-slot="{ id }" label="ПИН-код">
        <input :id="id" ref="pinInput" v-model="pin" class="pin" type="password" inputmode="numeric" pattern="[0-9]{4}"
               maxlength="4" autocomplete="off" title="4 цифры" required></FormField>
      <button class="btn" :disabled="busy">Войти</button>
    </form>
  </div>
</template>
