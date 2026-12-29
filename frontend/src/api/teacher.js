/* Запросы учителя. На бэкенде им соответствуют teacher_views.py в приложениях. */
import { http } from "./http";

const url = path => "teacher/" + path;

export const teacher = {
  setup: form => http.post(url("setup/"), form),
  login: (username, password) => http.post(url("login/"), { username, password }),
  logout: () => http.post(url("logout/")),

  home: () => http.get(url("classes/")),
  addClass: (grade, letter) => http.post(url("classes/"), { grade, letter }),
  schoolClass: id => http.get(url(`class/${id}/`)),
  archiveClass: id => http.delete(url(`class/${id}/`)),
  restoreClass: id => http.post(url(`class/${id}/restore/`)),
  addClassTeacher: (id, teacher) => http.post(url(`class/${id}/teachers/`), { teacher }),
  removeClassTeacher: (id, teacher) => http.delete(url(`class/${id}/teachers/${teacher}/`)),
  addStudent: (id, form) => http.post(url(`class/${id}/students/`), form),
  saveStudent: (id, form) => http.put(url(`student/${id}/`), form),
  archiveStudent: id => http.delete(url(`student/${id}/`)),
  restoreStudent: id => http.post(url(`student/${id}/restore/`)),

  topics: () => http.get(url("topics/")),
  topic: id => http.get(url(id ? `topic/${id}/` : "topic/new/")),
  saveTopic: (id, form) => id ? http.put(url(`topic/${id}/`), form) : http.post(url("topic/new/"), form),
  archiveTopic: id => http.delete(url(`topic/${id}/`)),
  restoreTopic: id => http.post(url(`topic/${id}/restore/`)),
  task: id => http.get(url(`task/${id}/`)),
  newTask: topicId => http.get(url(`topic/${topicId}/task/new/`)),
  saveTask: (id, topicId, form) =>
    id ? http.put(url(`task/${id}/`), form) : http.post(url(`topic/${topicId}/task/new/`), form),
  archiveTask: id => http.delete(url(`task/${id}/`)),
  restoreTask: id => http.post(url(`task/${id}/restore/`)),
  archive: () => http.get(url("archive/")),

  works: query => http.get(url("works/"), query),
  work: id => http.get(url(`work/${id}/`)),
  review: (id, form) => http.put(url(`work/${id}/`), form),
  returnWork: id => http.post(url(`work/${id}/return/`)),
  recheck: (id, outputs) => http.post(url(`work/${id}/recheck/`), { outputs }),
  activity: query => http.get(url("activity/"), query),
};
