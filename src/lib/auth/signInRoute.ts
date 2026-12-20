/** One shared import for route loading and intent-based prefetching. */
export const loadSignInPage = () => import("@/pages/auth/SignInPage").then(module => ({ default: module.SignInPage }));
export function prefetchSignIn() { void loadSignInPage().catch(() => undefined); }
