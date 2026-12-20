/** Share the registration import between React.lazy and navigation prefetching. */
export const loadSignUpPage = () => import("@/pages/auth/SignUpPage").then(module => ({ default: module.SignUpPage }));
export function prefetchSignUp() { void loadSignUpPage().catch(() => undefined); }
