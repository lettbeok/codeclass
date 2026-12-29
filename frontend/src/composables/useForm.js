import { ref } from "vue";

/** Отправка формы: блокирует кнопку и раскладывает ошибки сервера по полям. */
export function useForm() {
  const errors = ref({}), error = ref(""), busy = ref(false), failure = ref(null);

  async function send(action) {
    if (busy.value) return;
    busy.value = true;
    errors.value = {};
    error.value = "";
    failure.value = null;
    try {
      await action();
    } catch (e) {
      failure.value = e;
      errors.value = e.errors || {};
      error.value = errors.value.__all__?.join(" ") || e.message;
    } finally {
      busy.value = false;
    }
  }
  return { errors, error, busy, failure, send };
}
