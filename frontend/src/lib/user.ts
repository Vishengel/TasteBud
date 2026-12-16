import { useSyncExternalStore } from "react";

/** TasteBud has no sessions: the Spotify user id people connected with is remembered on this device. */
const KEY = "tastebud.userId";
const listeners = new Set<() => void>();

export function getUserId(): string {
  return localStorage.getItem(KEY) ?? "";
}

export function setUserId(userId: string): void {
  if (userId) localStorage.setItem(KEY, userId);
  else localStorage.removeItem(KEY);
  for (const listener of listeners) listener();
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export const useUserId = () => useSyncExternalStore(subscribe, getUserId);
