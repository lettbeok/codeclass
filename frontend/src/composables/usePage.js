import { onBeforeUnmount, ref, shallowRef, watch, watchEffect } from "vue";
import { useRoute, useRouter } from "vue-router";
import { loginPage } from "@/router";
import { forgetSession } from "@/stores/session";

/** Заголовок вкладки: строка или функция от данных страницы. */
export function setTitle(text) {
  document.title = text ? `${text} · CodeClass` : "CodeClass";
}

/** Загружает данные страницы и перезагружает их, когда меняются параметры после «?».
    Если вход закончился, переводит на страницу входа. */
export function usePage(load, title) {
  const route = useRoute(), router = useRouter();
  const data = shallowRef(null), error = ref("");
  const path = route.path;
  let last = 0;

  async function reload() {
    const mine = ++last;
    try {
      const result = await load(route);
      if (mine !== last) return;
      data.value = result;
      error.value = "";
    } catch (e) {
      if (mine !== last) return;
      if (e.status === 401) {
        forgetSession();
        router.replace(loginPage(route));
      } else error.value = e.message;
    }
  }
  watch(() => route.query, () => { if (route.path === path) reload(); });
  watchEffect(() => setTitle(typeof title === "function" ? data.value && title(data.value) : title));
  onBeforeUnmount(() => { last = -1; });
  reload();
  return { data, error, reload };
}
