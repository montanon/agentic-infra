import { useEffect, useState } from "react";

import type { Item } from "@/api/client";

type State =
  { kind: "loading" } | { kind: "error"; message: string } | { kind: "ready"; items: Item[] };

interface Props {
  load: () => Promise<Item[]>;
}

// Loading, error and empty are three different screens: an API failure must never look
// like an empty list.
export function ItemList({ load }: Props) {
  const [state, setState] = useState<State>({ kind: "loading" });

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

  // The region is there in every state: a screen reader announces what changes inside it.
  return (
    <>
      <div role="status">{message(state)}</div>
      {result(state)}
    </>
  );
}

function message(state: State) {
  switch (state.kind) {
    case "loading":
      return <p className="quiet wait">Loading…</p>;
    case "error":
      return null;
    case "ready":
      return state.items.length === 0 ? <p className="quiet">No items yet.</p> : null;
  }
}

function result(state: State) {
  switch (state.kind) {
    case "loading":
      return null;
    case "error":
      return <p role="alert">{state.message}</p>;
    case "ready":
      return state.items.length === 0 ? null : (
        <ul>
          {state.items.map((item) => (
            <li key={item.id}>{item.name}</li>
          ))}
        </ul>
      );
  }
}
