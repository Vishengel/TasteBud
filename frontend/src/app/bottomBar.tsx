import type { ReactNode } from "react";
import { createContext, useContext, useEffect } from "react";

/** While someone selects tracks, the selection bar takes the tab bar's place: one bar at the bottom at a time. */
export const BottomBarContext = createContext<(bar: ReactNode | null) => void>(() => {});

export function useBottomBar(bar: ReactNode | null) {
  const setBar = useContext(BottomBarContext);
  useEffect(() => {
    setBar(bar);
  }, [bar, setBar]);
  useEffect(() => () => setBar(null), [setBar]);
}
