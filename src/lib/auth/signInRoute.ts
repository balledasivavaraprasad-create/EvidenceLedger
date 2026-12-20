import { preloadableRoute } from "@/lib/navigation/preloadableRoute";

/** Share one prepared component between account links and the router. */
export const signInRoute = preloadableRoute(() => import("@/pages/auth/SignInPage").then(module => ({ default: module.SignInPage })));
export const loadSignInPage = signInRoute.load;
export function prefetchSignIn() { void signInRoute.load().catch(() => undefined); }
