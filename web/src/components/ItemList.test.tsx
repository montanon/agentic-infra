import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { Item } from "@/api/client";

import { ItemList } from "./ItemList";

const item: Item = { id: 1, name: "first", created_at: "2026-11-29T00:00:00Z", done: false };

// Tests that never click only need a save stub to satisfy the prop.
const saveOk = () => Promise.resolve(item);

const makeItem = (overrides: Partial<Item> & Pick<Item, "id" | "name">): Item => ({
  created_at: "2026-11-29T00:00:00Z",
  done: false,
  ...overrides,
});

describe("ItemList", () => {
  it("renders the items", async () => {
    render(<ItemList load={() => Promise.resolve([item])} save={saveOk} />);
    expect(await screen.findByText("first")).toBeInTheDocument();
  });

  it("shows an empty state, not a blank screen", async () => {
    render(<ItemList load={() => Promise.resolve([])} save={saveOk} />);
    expect(await screen.findByText("No items yet.")).toBeInTheDocument();
    expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("shows an API failure as an error, never as an empty list", async () => {
    render(
      <ItemList load={() => Promise.reject(new Error("Could not load items"))} save={saveOk} />
    );
    expect(await screen.findByRole("alert")).toHaveTextContent("Could not load items");
    expect(screen.queryByText("No items yet.")).not.toBeInTheDocument();
  });

  // ICK-11: a checkbox per item, checked when done is true.
  it("renders a checkbox per item, checked when done", async () => {
    const items = [
      makeItem({ id: 1, name: "undone", done: false }),
      makeItem({ id: 2, name: "finished", done: true }),
    ];
    render(<ItemList load={() => Promise.resolve(items)} save={saveOk} />);
    expect(await screen.findByRole("checkbox", { name: "undone" })).not.toBeChecked();
    expect(screen.getByRole("checkbox", { name: "finished" })).toBeChecked();
  });

  it("saves through the injected client when a box is clicked and reflects the saved state", async () => {
    const save = vi.fn((id: number, done: boolean) =>
      Promise.resolve(makeItem({ id, name: "undone", done }))
    );
    render(
      <ItemList load={() => Promise.resolve([makeItem({ id: 7, name: "undone" })])} save={save} />
    );
    const box = await screen.findByRole("checkbox", { name: "undone" });
    fireEvent.click(box);
    await waitFor(() => {
      expect(save).toHaveBeenCalledWith(7, true);
    });
    await waitFor(() => {
      expect(box).toBeChecked();
    });
  });

  it("rolls back and shows an error when saving fails, keeping the list", async () => {
    const save = vi.fn(() => Promise.reject(new Error("Could not save the item")));
    render(
      <ItemList load={() => Promise.resolve([makeItem({ id: 3, name: "undone" })])} save={save} />
    );
    const box = await screen.findByRole("checkbox", { name: "undone" });
    fireEvent.click(box);
    expect(await screen.findByRole("alert")).toHaveTextContent("Could not save the item");
    // The box reverts to its previous state and the list stays visible.
    await waitFor(() => {
      expect(box).not.toBeChecked();
    });
    expect(screen.getByText("undone")).toBeInTheDocument();
  });

  it("rolls back to the previous checked state when unchecking fails", async () => {
    const save = vi.fn(() => Promise.reject(new Error("Could not save the item")));
    render(
      <ItemList
        load={() => Promise.resolve([makeItem({ id: 4, name: "done item", done: true })])}
        save={save}
      />
    );
    const box = await screen.findByRole("checkbox", { name: "done item" });
    expect(box).toBeChecked();
    fireEvent.click(box);
    expect(await screen.findByRole("alert")).toHaveTextContent("Could not save the item");
    // Its previous state was checked, so it must return to checked, not a hardcoded unchecked.
    await waitFor(() => {
      expect(box).toBeChecked();
    });
  });
});
