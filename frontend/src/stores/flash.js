/* Сообщение об успехе вверху страницы. */
import { reactive } from "vue";

export const flash = reactive({ text: "", fresh: false });

/** Показать на текущей странице. */
export function say(text) {
  Object.assign(flash, { text, fresh: false });
}

/** Показать на следующей странице: вызывать перед переходом. */
export function sayNext(text) {
  Object.assign(flash, { text, fresh: true });
}

export function afterNavigation() {
  if (flash.fresh) flash.fresh = false;
  else flash.text = "";
}
