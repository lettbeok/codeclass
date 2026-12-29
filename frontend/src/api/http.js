/* Единственное место, где фронтенд обращается к сети. */
export class ApiError extends Error {
  constructor(message, status = 0, data = {}) {
    super(message);
    this.status = status;                 // 0: нет связи
    this.errors = data.errors || {};      // ошибки полей формы
    this.data = data;
  }
}

const csrf = () => document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1] || "";

async function request(method, url, body, options = {}) {
  const init = { method, cache: "no-store", headers: { Accept: "application/json" }, ...options };
  if (method !== "GET") {
    init.headers = { ...init.headers, "Content-Type": "application/json", "X-CSRFToken": csrf() };
    init.body = JSON.stringify(body ?? {});
  }
  let response, data;
  try {
    response = await fetch("/api/" + url, init);
    data = await response.json();
  } catch {
    throw new ApiError("Нет связи с сайтом. Попробуйте ещё раз.", response && !response.ok ? response.status : 0);
  }
  if (!response.ok) throw new ApiError(data.error || "Ошибка на сайте. Попробуйте ещё раз.", response.status, data);
  return data;
}

export const http = {
  get(url, query = {}) {
    const filled = Object.entries(query).filter(([, v]) => v !== "" && v != null);
    return request("GET", url + (filled.length ? "?" + new URLSearchParams(filled) : ""));
  },
  post: (url, body, options) => request("POST", url, body, options),
  put: (url, body) => request("PUT", url, body),
  delete: url => request("DELETE", url),
};
