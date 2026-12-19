/*
  Custom React hook that runs a function now, and then again every few seconds.
  This is how the "live" pages stay up to date (simple polling, no WebSockets needed).
  The interval is cleared automatically when the user leaves the page.
*/
import { useEffect, useRef } from "react";

export default function usePolling(callback, intervalMs = 5000, deps = []) {
  const savedCallback = useRef(callback);
  savedCallback.current = callback;

  useEffect(() => {
    savedCallback.current();
    const id = setInterval(() => savedCallback.current(), intervalMs);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [intervalMs, ...deps]);
}
