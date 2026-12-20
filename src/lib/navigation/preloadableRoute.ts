import { createElement, lazy, useState, type ComponentType } from "react";

/** A prepared page renders synchronously; a cold page keeps normal Suspense recovery. */
export function preloadableRoute(importPage: () => Promise<{ default: ComponentType }>) {
  let loaded: ComponentType | undefined;
  let pending: Promise<{ default: ComponentType }> | undefined;
  const load = () => {
    pending ??= importPage().then(module => {
      loaded = module.default;
      return module;
    }).catch(error => {
      pending = undefined;
      throw error;
    });
    return pending;
  };
  const LazyPage = lazy(load);
  function RoutePage() {
    // Keep the selected type stable for this mount so later renders preserve form state.
    const [Page] = useState<ComponentType>(() => loaded ?? LazyPage);
    return createElement(Page);
  }
  return { load, Component: RoutePage };
}
