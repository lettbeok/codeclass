/* Запросы ученика. На бэкенде им соответствуют student_views.py в приложениях. */
import { http } from "./http";

export const student = {
  session: () => http.get("session/"),
  classes: () => http.get("classes/"),
  studentsOf: classId => http.get(`students/${classId}/`),
  login: (student, pin) => http.post("login/", { student, pin }),
  logout: () => http.post("logout/"),

  topics: () => http.get("topics/"),
  topic: id => http.get(`topic/${id}/`),
  task: id => http.get(`task/${id}/`),
  scores: () => http.get("scores/"),

  saveDraft: (id, code, options) => http.post(`task/${id}/draft/`, { code }, options),
  check: (id, outputs) => http.post(`task/${id}/check/`, { outputs }),
  submit: (id, code, outputs) => http.post(`task/${id}/submit/`, { code, outputs }),
  event: data => http.post("event/", data, { keepalive: true }),
};
