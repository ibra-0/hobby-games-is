import { useEffect, useState } from "react";
import { requestApi } from "./api";

type Resource<T> =
  | { status: "loading" }
  | { status: "ready"; data: T }
  | { status: "error"; message: string };

export function useApiResource<T>(path: string, accessToken?: string) {
  const [resource, setResource] = useState<Resource<T>>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setResource({ status: "loading" });
    requestApi<T>(path, { signal: controller.signal, accessToken })
      .then((data) => setResource({ status: "ready", data }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const message = error instanceof Error ? error.message : "The request failed.";
        setResource({ status: "error", message });
      });
    return () => controller.abort();
  }, [path, accessToken, attempt]);

  return { resource, reload: () => setAttempt((count) => count + 1) };
}
