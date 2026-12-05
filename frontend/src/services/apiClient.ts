import type {
  AuthResponse,
  BeforeYouActResponse,
  FeedbackType,
  IncidentDetailResponse,
  IncidentSummary,
  MessageAnalysisResponse,
  MessageFeedbackResponse,
  MessageInputPayload,
  MessageResponse,
  ScanHistoryItem,
  ScanHistoryListResponse,
  SupportedLanguage,
  URLAnalysisResponse,
  UserProfile,
} from '../types/api';

const API_BASE = '/api/v1';

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
    this.detail = detail;
  }
}

let inMemoryAccessToken: string | null = null;
let inMemoryCsrfToken: string | null = null;
let refreshPromise: Promise<AuthResponse | null> | null = null;

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

export function setAuthSession(accessToken: string | null, csrfToken: string | null): void {
  inMemoryAccessToken = accessToken;
  inMemoryCsrfToken = csrfToken;
}

export function clearAuthSession(): void {
  inMemoryAccessToken = null;
  inMemoryCsrfToken = null;
}

export function readCookie(name: string): string | null {
  const prefix = `${encodeURIComponent(name)}=`;
  const parts = document.cookie.split(';');
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return null;
}

async function parseErrorMessage(response: Response): Promise<string> {
  try {
    const data = await response.json();
    if (typeof data?.detail === 'string') {
      return data.detail;
    }
    if (Array.isArray(data?.errors) && data.errors.length > 0) {
      return data.errors.map((err: { msg?: string }) => err.msg).filter(Boolean).join(' ');
    }
  } catch {
    // Non-JSON response
  }
  return `Request failed with status ${response.status}`;
}

export async function tryRefreshSession(): Promise<AuthResponse | null> {
  if (refreshPromise) {
    return refreshPromise;
  }

  refreshPromise = (async () => {
    const csrf = inMemoryCsrfToken || readCookie('safesphere_csrf_token');
    if (!csrf) {
      return null;
    }

    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
      headers: {
        'X-CSRF-Token': csrf,
      },
    });

    if (!res.ok) {
      clearAuthSession();
      return null;
    }

    const data: AuthResponse = await res.json();
    setAuthSession(data.access_token, data.csrf_token);
    return data;
  })().finally(() => {
    refreshPromise = null;
  });

  return refreshPromise;
}

async function request<T>(
  path: string,
  options: RequestInit & { auth?: boolean; retryOn401?: boolean } = {}
): Promise<T> {
  const { auth = false, retryOn401 = true, headers, ...rest } = options;
  const reqHeaders = new Headers(headers || {});

  if (!reqHeaders.has('Content-Type') && rest.body) {
    reqHeaders.set('Content-Type', 'application/json');
  }

  if (auth && inMemoryAccessToken) {
    reqHeaders.set('Authorization', `Bearer ${inMemoryAccessToken}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...rest,
    credentials: 'include',
    headers: reqHeaders,
  });

  if (response.status === 401 && auth && retryOn401) {
    const refreshed = await tryRefreshSession();
    if (refreshed) {
      reqHeaders.set('Authorization', `Bearer ${refreshed.access_token}`);
      const retryRes = await fetch(`${API_BASE}${path}`, {
        ...rest,
        credentials: 'include',
        headers: reqHeaders,
      });
      if (!retryRes.ok) {
        throw new ApiError(retryRes.status, await parseErrorMessage(retryRes));
      }
      return retryRes.json() as Promise<T>;
    }
  }

  if (!response.ok) {
    throw new ApiError(response.status, await parseErrorMessage(response));
  }

  return response.json() as Promise<T>;
}

export const authApi = {
  async register(payload: {
    full_name: string;
    email: string;
    password: string;
    confirm_password: string;
    accept_terms: boolean;
  }): Promise<AuthResponse> {
    const data = await request<AuthResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    setAuthSession(data.access_token, data.csrf_token);
    return data;
  },

  async login(payload: {
    email: string;
    password: string;
    remember_me: boolean;
  }): Promise<AuthResponse> {
    const data = await request<AuthResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    setAuthSession(data.access_token, data.csrf_token);
    return data;
  },

  async logout(): Promise<MessageResponse> {
    const csrf = inMemoryCsrfToken || readCookie('safesphere_csrf_token') || '';
    try {
      return await request<MessageResponse>('/auth/logout', {
        method: 'POST',
        headers: { 'X-CSRF-Token': csrf },
      });
    } finally {
      clearAuthSession();
    }
  },

  async me(): Promise<UserProfile> {
    return request<UserProfile>('/auth/me', { auth: true });
  },

  async forgotPassword(email: string): Promise<MessageResponse> {
    return request<MessageResponse>('/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ email }),
    });
  },

  async resetPassword(payload: {
    token: string;
    new_password: string;
    confirm_password: string;
  }): Promise<MessageResponse> {
    return request<MessageResponse>('/auth/reset-password', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async verifyEmail(token: string): Promise<MessageResponse> {
    return request<MessageResponse>('/auth/verify-email', {
      method: 'POST',
      body: JSON.stringify({ token }),
    });
  },

  async resendVerification(email?: string): Promise<MessageResponse> {
    return request<MessageResponse>('/auth/resend-verification', {
      method: 'POST',
      auth: Boolean(inMemoryAccessToken),
      body: JSON.stringify(email ? { email } : {}),
    });
  },
};

export const usersApi = {
  async updateProfile(payload: {
    full_name: string;
    preferred_language: string;
  }): Promise<UserProfile> {
    return request<UserProfile>('/users/me', {
      method: 'PATCH',
      auth: true,
      body: JSON.stringify(payload),
    });
  },

  async changePassword(payload: {
    current_password: string;
    new_password: string;
    confirm_password: string;
  }): Promise<MessageResponse> {
    const res = await request<MessageResponse>('/users/change-password', {
      method: 'POST',
      auth: true,
      body: JSON.stringify(payload),
    });
    clearAuthSession();
    return res;
  },

  async deleteAccount(password: string): Promise<MessageResponse> {
    const res = await request<MessageResponse>('/users/me', {
      method: 'DELETE',
      auth: true,
      body: JSON.stringify({ password }),
    });
    clearAuthSession();
    return res;
  },
};

export const messageApi = {
  async getSupportedLanguages(): Promise<{ languages: SupportedLanguage[] }> {
    return request<{ languages: SupportedLanguage[] }>('/message-intelligence/supported-languages');
  },

  async getSupportedCategories(): Promise<{ categories: string[] }> {
    return request<{ categories: string[] }>('/message-intelligence/supported-categories');
  },

  async analyzeGuest(payload: MessageInputPayload): Promise<MessageAnalysisResponse> {
    return request<MessageAnalysisResponse>('/message-intelligence/guest/analyze', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async analyzeAuthenticated(payload: MessageInputPayload): Promise<MessageAnalysisResponse> {
    return request<MessageAnalysisResponse>('/message-intelligence/analyze', {
      method: 'POST',
      auth: true,
      body: JSON.stringify(payload),
    });
  },

  async saveConfirmedAnalysis(payload: MessageInputPayload): Promise<MessageAnalysisResponse> {
    return request<MessageAnalysisResponse>('/message-intelligence/save', {
      method: 'POST',
      auth: true,
      body: JSON.stringify(payload),
    });
  },

  async listHistory(params?: {
    limit?: number;
    offset?: number;
    risk_category?: string;
    category?: string;
    search?: string;
  }): Promise<ScanHistoryListResponse> {
    const qs = new URLSearchParams();
    if (params?.limit) qs.set('limit', String(params.limit));
    if (params?.offset) qs.set('offset', String(params.offset));
    if (params?.risk_category) qs.set('risk_category', params.risk_category);
    if (params?.category) qs.set('category', params.category);
    if (params?.search) qs.set('search', params.search);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<ScanHistoryListResponse>(`/message-intelligence/history${suffix}`, {
      auth: true,
    });
  },

  async getHistoryItem(scanId: string): Promise<ScanHistoryItem> {
    return request<ScanHistoryItem>(`/message-intelligence/history/${scanId}`, {
      auth: true,
    });
  },

  async deleteScan(scanId: string): Promise<MessageResponse> {
    return request<MessageResponse>(`/message-intelligence/history/${scanId}`, {
      method: 'DELETE',
      auth: true,
    });
  },

  async clearHistory(): Promise<MessageResponse> {
    return request<MessageResponse>('/message-intelligence/history', {
      method: 'DELETE',
      auth: true,
    });
  },

  async submitFeedback(payload: {
    scan_id: string;
    feedback_type: FeedbackType;
    comment?: string;
  }): Promise<MessageFeedbackResponse> {
    return request<MessageFeedbackResponse>('/message-intelligence/feedback', {
      method: 'POST',
      auth: true,
      body: JSON.stringify(payload),
    });
  },
};

export const beforeYouActApi = {
  async evaluateGuest(payload: {
    scenario_type: string;
    situation: string;
    channel?: string;
    amount_involved?: string;
  }): Promise<BeforeYouActResponse> {
    return request<BeforeYouActResponse>('/before-you-act/guest/evaluate', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async evaluateAuthenticated(payload: {
    scenario_type: string;
    situation: string;
    channel?: string;
    amount_involved?: string;
    save_to_history?: boolean;
  }): Promise<BeforeYouActResponse> {
    return request<BeforeYouActResponse>('/before-you-act/evaluate', {
      method: 'POST',
      auth: true,
      body: JSON.stringify(payload),
    });
  },
};

export const urlApi = {
  async analyzeGuest(payload: { url: string; context_note?: string }): Promise<URLAnalysisResponse> {
    return request<URLAnalysisResponse>('/url-intelligence/guest/analyze', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  async analyzeAuthenticated(payload: {
    url: string;
    context_note?: string;
    save_to_history?: boolean;
  }): Promise<URLAnalysisResponse> {
    return request<URLAnalysisResponse>('/url-intelligence/analyze', {
      method: 'POST',
      auth: true,
      body: JSON.stringify(payload),
    });
  },
};

export const scamJourneyApi = {
  async listIncidents(): Promise<IncidentSummary[]> {
    return request<IncidentSummary[]>('/scam-journey/incidents', { auth: true });
  },

  async createIncident(payload: {
    title: string;
    description: string;
    suspected_category: string;
    notes?: string;
  }): Promise<IncidentDetailResponse> {
    return request<IncidentDetailResponse>('/scam-journey/incidents', {
      method: 'POST',
      auth: true,
      body: JSON.stringify(payload),
    });
  },

  async getIncident(incidentId: string): Promise<IncidentDetailResponse> {
    return request<IncidentDetailResponse>(`/scam-journey/incidents/${incidentId}`, {
      auth: true,
    });
  },

  async updateIncident(
    incidentId: string,
    payload: { status?: string; notes?: string; actions_taken?: string[] }
  ): Promise<IncidentDetailResponse> {
    return request<IncidentDetailResponse>(`/scam-journey/incidents/${incidentId}`, {
      method: 'PATCH',
      auth: true,
      body: JSON.stringify(payload),
    });
  },

  async addEvidence(
    incidentId: string,
    payload: {
      evidence_type: string;
      label: string;
      raw_value: string;
      source?: 'user_submitted' | 'module_scan';
    }
  ): Promise<IncidentDetailResponse> {
    return request<IncidentDetailResponse>(`/scam-journey/incidents/{incident_id}/evidence`.replace('{incident_id}', incidentId), {
      method: 'POST',
      auth: true,
      body: JSON.stringify(payload),
    });
  },

  async deleteIncident(incidentId: string): Promise<MessageResponse> {
    return request<MessageResponse>(`/scam-journey/incidents/${incidentId}`, {
      method: 'DELETE',
      auth: true,
    });
  },
};
