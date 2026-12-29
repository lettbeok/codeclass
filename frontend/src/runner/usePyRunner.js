import { onBeforeUnmount } from "vue";
import { PyRunner } from "./PyRunner";

/** Возвращает функцию, которая создаёт запускатель при первом вызове. Он удаляется вместе с компонентом. */
export function usePyRunner(options) {
  let runner = null;
  onBeforeUnmount(() => runner?.destroy());
  return () => runner ||= new PyRunner(options);
}
