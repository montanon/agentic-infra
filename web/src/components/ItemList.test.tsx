import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { Item } from "@/api/client";

import { ItemList } from "./ItemList";

const item: Item = { id: 1, name: "first", created_at: "2026-11-29T00:00:00Z" };

describe("ItemList", () => {
  it("renders the items", async () => {
    render(<ItemList load={() => Promise.resolve([item])} />);
    expect(await screen.findByText("first")).toBeInTheDocument();
  });

  it("shows an empty state, not a blank screen", async () => {
    render(<ItemList load={() => Promise.resolve([])} />);
    expect(await screen.findByText("No items yet.")).toBeInTheDocument();
  });

  it("shows an API failure as an error, never as an empty list", async () => {
    render(<ItemList load={() => Promise.reject(new Error("Could not load items"))} />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Could not load items");
    expect(screen.queryByText("No items yet.")).not.toBeInTheDocument();
  });

  it("announces the wait and the empty list in one region that stays", async () => {
    let finish: (items: Item[]) => void = () => undefined;
    const pending = new Promise<Item[]>((resolve) => (finish = resolve));
    render(<ItemList load={() => pending} />);
    const status = screen.getByRole("status");
    expect(status).toHaveTextContent("Loading…");
    finish([]);
    expect(await screen.findByText("No items yet.")).toBeInTheDocument();
    expect(screen.getByRole("status")).toBe(status);
    expect(status).toHaveTextContent("No items yet.");
  });

  it("leaves the region empty when there are items", async () => {
    render(<ItemList load={() => Promise.resolve([item])} />);
    await screen.findByText("first");
    expect(screen.getByRole("status")).toBeEmptyDOMElement();
  });

  it("announces an error as an alert only, not in the region too", async () => {
    render(<ItemList load={() => Promise.reject(new Error("Could not load items"))} />);
    await screen.findByRole("alert");
    expect(screen.getByRole("status")).toBeEmptyDOMElement();
  });
});
