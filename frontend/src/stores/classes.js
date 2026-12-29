/* Классы учителя и выбранный класс. Список загружает меню классов в шапке, пользуются им и страницы. */
import { computed, reactive } from "vue";
import { teacher as api } from "@/api/teacher";

const LAST = "teacher-class";       // класс, с которым работали в прошлый раз
const empty = () => ({ items: [], grades: [], letters: [], loaded: false, error: "", adding: false });

/** adding: открыто окно «Новый класс». */
export const classes = reactive({ ...empty(), chosen: Number(localStorage.getItem(LAST)) });
export const currentClass = computed(() => classes.items.find(c => c.id === classes.chosen) || classes.items[0]);
export const classLink = id => ({ name: "teacher", query: { class: id } });

export function chooseClass(id) {
  classes.chosen = id;
  localStorage.setItem(LAST, id);
}

let last = 0;
export async function loadClasses() {
  const mine = ++last;
  try {
    const { classes: items, grades, letters } = await api.home();
    if (mine === last) Object.assign(classes, { items, grades, letters, loaded: true, error: "" });
  } catch (e) {
    if (mine === last) classes.error = e.message;
  }
}

/** Учитель вышел: следующий не должен увидеть чужой список. */
export function forgetClasses() {
  last++;
  Object.assign(classes, empty());
}
