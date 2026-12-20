export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

export function formatDuration(ms: number | null | undefined): string {
  if (!ms) return "";
  const seconds = Math.round(ms / 1000);
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

const dateFormat = new Intl.DateTimeFormat("en-GB", { weekday: "short", day: "numeric", month: "short" });
export const formatDate = (iso: string) => dateFormat.format(new Date(`${iso}T12:00:00`));

const timeAgo = new Intl.RelativeTimeFormat("en", { numeric: "auto" });
export function formatTimeAgo(iso: string): string {
  const minutes = Math.round((new Date(iso).getTime() - Date.now()) / 60000);
  if (Math.abs(minutes) < 60) return timeAgo.format(minutes, "minute");
  const hours = Math.round(minutes / 60);
  if (Math.abs(hours) < 48) return timeAgo.format(hours, "hour");
  return timeAgo.format(Math.round(hours / 24), "day");
}

export const todayIso = () => new Date().toISOString().slice(0, 10);

export const errorMessage = (error: unknown) => (error instanceof Error ? error.message : String(error));
