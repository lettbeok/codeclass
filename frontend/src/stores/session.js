/* Кто вошёл на сайт. */
import { reactive } from "vue";
import { student as api } from "@/api/student";
import { teacher as teacherApi } from "@/api/teacher";

export const session = reactive({ loaded: false, student: null, teacher: null, configured: true });

export async function loadSession() {
  Object.assign(session, await api.session(), { loaded: true });
}

/** Сессия на сервере закончилась. */
export function forgetSession() {
  session.student = session.teacher = null;
}

/* Дела, которые нужно закончить от имени текущего ученика: сохранить черновик, отправить журнал. */
const beforeLogout = new Set();
export function onBeforeLogout(action) {
  beforeLogout.add(action);
  return () => beforeLogout.delete(action);
}

export async function logout() {
  await Promise.allSettled([...beforeLogout].map(action => action()));
  await (session.teacher ? teacherApi : api).logout();
  forgetSession();
}
