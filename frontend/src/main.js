import { createApp } from "vue";
import App from "./App.vue";
import "./assets/style.css";
import { router } from "./router";

// Сайт обновили, пока страница была открыта: старых файлов уже нет, загружаем новую версию.
addEventListener("vite:preloadError", () => location.reload());

createApp(App).use(router).mount("#app");
