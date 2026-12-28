import { history } from "../../texts/history";

const time = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit" });
const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });

/** "Today, 14:05", "Yesterday, 09:30" or "26 Dec 2026", in the time of the user. */
export function friendlyDate(text: string, now = new Date()): string {
  const date = new Date(text);
  const yesterday = new Date(now);
  yesterday.setDate(now.getDate() - 1);
  if (date.toDateString() === now.toDateString()) return history.today(time.format(date));
  if (date.toDateString() === yesterday.toDateString()) return history.yesterday(time.format(date));
  return day.format(date);
}
