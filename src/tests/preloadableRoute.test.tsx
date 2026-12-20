import { Suspense, useState } from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { preloadableRoute } from "@/lib/navigation/preloadableRoute";

it("deduplicates imports and renders a prepared destination without a loading fallback", async () => {
  function Page() {
    const [count, setCount] = useState(0);
    return <button onClick={() => setCount(count + 1)}>Edits {count}</button>;
  }
  const importer = vi.fn(async () => ({ default: Page }));
  const route = preloadableRoute(importer);
  await Promise.all([route.load(), route.load()]);
  expect(importer).toHaveBeenCalledTimes(1);
  const view = <Suspense fallback={<p>Opening route</p>}><route.Component /></Suspense>;
  const { rerender } = render(view);
  expect(screen.queryByText("Opening route")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button"));
  rerender(<Suspense fallback={<p>Opening route</p>}><route.Component /></Suspense>);
  expect(screen.getByRole("button", { name: "Edits 1" })).toBeVisible();
});

it("allows an intent download to retry after a transient failure", async () => {
  const importer = vi.fn<() => Promise<{default: () => null}>>()
    .mockRejectedValueOnce(new Error("Offline"))
    .mockResolvedValue({ default: () => null });
  const route = preloadableRoute(importer);
  await expect(route.load()).rejects.toThrow("Offline");
  await expect(route.load()).resolves.toHaveProperty("default");
  expect(importer).toHaveBeenCalledTimes(2);
});
