import { preloadableRoute } from "@/lib/navigation/preloadableRoute";

/** Share one prepared component between account links and the router. */
export const signUpRoute = preloadableRoute(() => import("@/pages/auth/SignUpPage").then(module => ({ default: module.SignUpPage })));
export const loadSignUpPage = signUpRoute.load;
export function prefetchSignUp() { void signUpRoute.load().catch(() => undefined); }
