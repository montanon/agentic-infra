import { useEffect, useState } from "react";

import type { Item } from "@/api/client";

type State =
  { kind: "loading" } | { kind: "error"; message: string } | { kind: "ready"; items: Item[] };

interface Props {
  load: () => Promise<Item[]>;
  save: (id: number, done: boolean) => Promise<Item>;
}

// Loading, error and empty are three different screens: an API failure must never look
// like an empty list.
export function ItemList({ load, save }: Props) {
  const [state, setState] = useState<State>({ kind: "loading" });
  const [saveError, setSaveError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    load().then(
      (items) => {
        if (live) setState({ kind: "ready", items });
      },
      (err: unknown) => {
        if (live)
          setState({ kind: "error", message: err instanceof Error ? err.message : "Error" });
      }
    );
    return () => {
      live = false;
    };
  }, [load]);

  function handleChange(item: Item, nextDone: boolean) {
    if (state.kind !== "ready") return;
    // Optimistically update. Use a functional update so two quick toggles do not each
    // overwrite the other from the same stale snapshot.
    setState((prev) => {
      if (prev.kind !== "ready") return prev;
      return {
        kind: "ready",
        items: prev.items.map((i) => (i.id === item.id ? { ...i, done: nextDone } : i)),
      };
    });
    setSaveError(null);
    save(item.id, nextDone).then(
      (saved) => {
        setState((prev) => {
          if (prev.kind !== "ready") return prev;
          return {
            kind: "ready",
            items: prev.items.map((i) => (i.id === saved.id ? saved : i)),
          };
        });
      },
      (err: unknown) => {
        // Revert on failure
        setState((prev) => {
          if (prev.kind !== "ready") return prev;
          return {
            kind: "ready",
            items: prev.items.map((i) => (i.id === item.id ? { ...i, done: item.done } : i)),
          };
        });
        setSaveError(err instanceof Error ? err.message : "Error");
      }
    );
  }

  switch (state.kind) {
    case "loading":
      return <p>Loading…</p>;
    case "error":
      return <p role="alert">{state.message}</p>;
    case "ready":
      return state.items.length === 0 ? (
        <p>No items yet.</p>
      ) : (
        <>
          {saveError !== null && <p role="alert">{saveError}</p>}
          <ul>
            {state.items.map((item) => (
              <li key={item.id}>
                <label>
                  <input
                    type="checkbox"
                    checked={item.done}
                    onChange={(e) => {
                      handleChange(item, e.target.checked);
                    }}
                  />
                  {item.name}
                </label>
              </li>
            ))}
          </ul>
        </>
      );
  }
}
