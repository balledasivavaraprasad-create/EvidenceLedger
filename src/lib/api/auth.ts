import { apiRequest } from "./client";
import type {
  AuthCapabilitiesResponse,
  GoogleOAuthCallbackResponse,
  GoogleOAuthStartResponse,
  LoginResponse,
  MfaConfirmResponse,
  MfaSetupResponse,
  RecoverAccountResponse,
  RegisterRequest,
  RegisterResponse,
  UsernameAvailabilityResponse,
  UserPublic,
} from "./contracts";

export const authApi = {
  getCapabilities(signal?: AbortSignal): Promise<AuthCapabilitiesResponse> {
    return apiRequest<AuthCapabilitiesResponse>("/api/v1/auth/capabilities", {
      signal,
      skipAuthRefresh: true,
    });
  },

  checkUsername(username: string, signal?: AbortSignal): Promise<UsernameAvailabilityResponse> {
    const query = new URLSearchParams({ username });
    return apiRequest<UsernameAvailabilityResponse>(`/api/v1/auth/check-username?${query}`, {
      signal,
      skipAuthRefresh: true,
    });
  },

  register(payload: RegisterRequest): Promise<RegisterResponse> {
    return apiRequest<RegisterResponse>("/api/v1/auth/register", {
      method: "POST",
      body: payload,
      skipAuthRefresh: true,
    });
  },

  verifyEmail(token: string): Promise<UserPublic> {
    return apiRequest<UserPublic>("/api/v1/auth/verify-email", {
      method: "POST",
      body: { token },
      skipAuthRefresh: true,
    });
  },

  resendVerification(email: string): Promise<RecoverAccountResponse> {
    return apiRequest<RecoverAccountResponse>("/api/v1/auth/resend-verification", {
      method: "POST",
      body: { email },
      skipAuthRefresh: true,
    });
  },

  login(identifier: string, password: string): Promise<LoginResponse> {
    return apiRequest<LoginResponse>("/api/v1/auth/login", {
      method: "POST",
      body: { identifier, password },
      skipAuthRefresh: true,
    });
  },

  completeMfaChallenge(challengeToken: string, code: string): Promise<LoginResponse> {
    return apiRequest<LoginResponse>("/api/v1/auth/mfa/challenge", {
      method: "POST",
      body: { challenge_token: challengeToken, code },
      skipAuthRefresh: true,
    });
  },

  setupMfa(): Promise<MfaSetupResponse> {
    return apiRequest<MfaSetupResponse>("/api/v1/auth/mfa/setup", {
      method: "POST",
    });
  },

  confirmMfa(code: string): Promise<MfaConfirmResponse> {
    return apiRequest<MfaConfirmResponse>("/api/v1/auth/mfa/confirm", {
      method: "POST",
      body: { code },
    });
  },

  disableMfa(password: string, code: string): Promise<UserPublic> {
    return apiRequest<UserPublic>("/api/v1/auth/mfa/disable", {
      method: "POST",
      body: { password, code },
    });
  },

  recoverAccount(email: string): Promise<RecoverAccountResponse> {
    return apiRequest<RecoverAccountResponse>("/api/v1/auth/recover-account", {
      method: "POST",
      body: { email },
      skipAuthRefresh: true,
    });
  },

  resetPassword(token: string, newPassword: string): Promise<RecoverAccountResponse> {
    return apiRequest<RecoverAccountResponse>("/api/v1/auth/reset-password", {
      method: "POST",
      body: { token, new_password: newPassword },
      skipAuthRefresh: true,
    });
  },

  getMe(signal?: AbortSignal): Promise<UserPublic> {
    return apiRequest<UserPublic>("/api/v1/auth/me", { signal });
  },

  updateProfile(firstName: string, lastName: string): Promise<UserPublic> {
    return apiRequest<UserPublic>("/api/v1/auth/profile", {
      method: "PATCH",
      body: { first_name: firstName, last_name: lastName },
    });
  },

  changePassword(currentPassword: string, newPassword: string): Promise<RecoverAccountResponse> {
    return apiRequest<RecoverAccountResponse>("/api/v1/auth/change-password", {
      method: "POST",
      body: { current_password: currentPassword, new_password: newPassword },
    });
  },

  logout(): Promise<void> {
    return apiRequest<void>("/api/v1/auth/logout", { method: "POST", skipAuthRefresh: true });
  },

  logoutAll(): Promise<void> {
    return apiRequest<void>("/api/v1/auth/logout-all", { method: "POST" });
  },

  startGoogleOAuth(signal?: AbortSignal): Promise<GoogleOAuthStartResponse> {
    return apiRequest<GoogleOAuthStartResponse>("/api/v1/auth/oauth/google/start", {
      // Allow the API to resume from idle without extending unrelated requests.
      timeoutMs: 90_000,
      signal,
      skipAuthRefresh: true,
    });
  },

  exchangeGoogleOAuth(code: string, state: string): Promise<GoogleOAuthCallbackResponse> {
    return apiRequest<GoogleOAuthCallbackResponse>("/api/v1/auth/oauth/google/callback", {
      timeoutMs: 90_000,
      method: "POST",
      body: { code, state },
      skipAuthRefresh: true,
    });
  },

  completeGoogleOnboarding(onboardingToken: string, username: string): Promise<LoginResponse> {
    return apiRequest<LoginResponse>("/api/v1/auth/oauth/google/complete-onboarding", {
      method: "POST",
      body: { onboarding_token: onboardingToken, username },
      skipAuthRefresh: true,
    });
  },
};
