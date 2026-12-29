/* Адреса страниц. role: кому открыта страница, width: ширина (narrow, tiny). */
import { createRouter, createWebHistory } from "vue-router";
import { afterNavigation } from "./stores/flash";
import { loadSession, session } from "./stores/session";

const student = name => () => import(`./views/student/${name}.vue`);
const teacher = name => () => import(`./views/teacher/${name}.vue`);

const routes = [
  // ученик; тему и задачу открывает и учитель, в режиме просмотра
  { path: "/", name: "home", component: student("HomeView"), meta: { role: "student", width: "narrow" } },
  { path: "/login/", name: "login", component: student("LoginView"), meta: { width: "tiny" } },
  { path: "/topic/:id(\\d+)/", name: "topic", component: student("TopicView"), meta: { role: "any", width: "narrow" } },
  { path: "/task/:id(\\d+)/", name: "task", component: student("TaskView"), meta: { role: "any" } },
  { path: "/scores/", name: "scores", component: student("ScoresView"), meta: { role: "student", width: "narrow" } },
  { path: "/profile/", name: "profile", component: () => import("./views/ProfileView.vue"), meta: { role: "any", width: "narrow" } },
  // учитель
  { path: "/teacher/setup/", name: "teacher_setup", component: teacher("SetupView"), meta: { width: "narrow" } },
  { path: "/teacher/login/", name: "teacher_login", component: teacher("LoginView"), meta: { width: "tiny" } },
  ...[
    { path: "", name: "teacher", component: teacher("HomeView") },
    { path: "class/:id(\\d+)/", name: "class", redirect: to => ({ name: "teacher", query: { class: to.params.id } }) },
    { path: "class/:id(\\d+)/pins/", name: "class_pins", component: teacher("PinsView") },
    { path: "topics/", name: "topics", component: teacher("TopicsView"), meta: { width: "narrow" } },
    { path: "archive/", name: "archive", component: teacher("ArchiveView"), meta: { width: "narrow" } },
    { path: "topic/new/", name: "topic_new", component: teacher("TopicFormView"), meta: { width: "narrow" } },
    { path: "topic/:id(\\d+)/", name: "topic_edit", component: teacher("TopicFormView"), meta: { width: "narrow" } },
    { path: "topic/:topicId(\\d+)/task/new/", name: "task_new", component: teacher("TaskFormView"), meta: { width: "narrow" } },
    { path: "task/:id(\\d+)/", name: "task_edit", component: teacher("TaskFormView"), meta: { width: "narrow" } },
    { path: "works/", name: "works", component: teacher("WorksView") },
    { path: "work/:id(\\d+)/", name: "work", component: teacher("WorkView") },
    { path: "activity/", name: "activity", component: teacher("ActivityView") },
  ].map(r => ({ ...r, path: "/teacher/" + r.path, meta: { ...r.meta, role: "teacher" } })),
  { path: "/:rest(.*)*", name: "not_found", component: () => import("./views/NotFoundView.vue"), meta: { width: "narrow" } },
];

export const router = createRouter({
  history: createWebHistory("/"),
  routes,
  scrollBehavior: (to, from, saved) => saved || (to.path === from.path ? undefined : { top: 0 }),
});

/** Куда отправить того, кто не вошёл. */
export function loginPage(route) {
  return route.meta.role === "teacher"
    ? { name: "teacher_login", query: { next: route.fullPath } }
    : { name: "login" };
}

router.beforeEach(async to => {
  if (!session.loaded) {
    try { await loadSession(); } catch { return; }      // страница сама покажет, что нет связи
  }
  const { role } = to.meta;
  if (to.name === "login" && session.student) return { name: "home" };
  if (to.name === "teacher_login" && session.teacher) return { name: "teacher" };
  if (to.name === "teacher_login" && !session.configured) return { name: "teacher_setup" };
  if (to.name === "teacher_setup" && session.configured) return { name: "teacher_login" };
  const allowed = !role || (role === "any" ? session.student || session.teacher : session[role]);
  if (!allowed) return loginPage(to);
});
router.afterEach((to, from, failure) => {
  if (!failure && to.path !== from.path) afterNavigation();
});
