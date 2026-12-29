/* Сервер присылает время уже в поясе школы ("2026-12-29T12:40:05+05:00"), поэтому берём цифры как есть. */
function parts(iso) {
  const [date, time] = iso.split("T"), [y, m, d] = date.split("-");
  return { y, m, d, hm: time.slice(0, 5), hms: time.slice(0, 8) };
}
export const dateTime = iso => { const p = parts(iso); return `${p.d}.${p.m}.${p.y} ${p.hm}`; };
export const dateTimeSeconds = iso => { const p = parts(iso); return `${p.d}.${p.m}.${p.y} ${p.hms}`; };
