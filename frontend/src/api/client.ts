import { getLang } from "../i18n";
import type * as T from "./types";

const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? "";
const TOKEN_KEY = "tb_token";

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

/** Error with the backend's { error: { code, message, details } } shape. */
export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string, public details?: unknown) {
    super(message);
  }
}

let onUnauthorized: () => void = () => {};
export const setUnauthorizedHandler = (fn: () => void) => { onUnauthorized = fn; };

async function request<R>(method: string, path: string, body?: unknown, isForm = false): Promise<R> {
  const headers: Record<string, string> = { "Accept-Language": getLang() };
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined && !isForm) headers["Content-Type"] = "application/json";
  let response: Response;
  try {
    response = await fetch(`${BASE}/api${path}`, {
      method, headers,
      body: body === undefined ? undefined : isForm ? (body as FormData) : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "network_error", "Can't reach the server. Check that the backend is running.");
  }
  if (response.status === 204) return undefined as R;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const err = data?.error;
    if (response.status === 401 && path !== "/auth/login") onUnauthorized();
    throw new ApiError(response.status, err?.code ?? "error", err?.message ?? "Something went wrong.", err?.details);
  }
  return data as R;
}

const get = <R,>(p: string) => request<R>("GET", p);
const put = <R,>(p: string, b?: unknown) => request<R>("PUT", p, b ?? {});
const post = <R,>(p: string, b?: unknown) => request<R>("POST", p, b ?? {});

export const api = {
  register: (b: { full_name: string; email: string; password: string }) => post<T.TokenResponse>("/auth/register", b),
  login: (b: { email: string; password: string }) => post<T.TokenResponse>("/auth/login", b),
  me: () => get<T.User>("/auth/me"),

  profile: () => get<T.ProfileData>("/me/profile"),
  saveProfile: (b: T.ProfileData) => put<T.ProfileData>("/me/profile", b),
  community: () => get<T.Community>("/community"),

  dashboard: () => get<T.Dashboard>("/dashboard"),

  courses: () => get<T.Course[]>("/courses"),
  course: (id: number) => get<T.Course>(`/courses/${id}`),
  createCourse: (b: { title: string; description?: string | null }) => post<T.Course>("/courses", b),
  deleteCourse: (id: number) => request<void>("DELETE", `/courses/${id}`),
  materials: (id: number) => get<T.Material[]>(`/courses/${id}/materials`),
  uploadMaterial: (id: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<T.Material>("POST", `/courses/${id}/materials`, form, true);
  },
  addText: (id: number, b: { title: string; text: string }) => post<T.Material>(`/courses/${id}/materials/text`, b),
  deleteMaterial: (id: number, mid: number) => request<void>("DELETE", `/courses/${id}/materials/${mid}`),
  analyze: (id: number) => post<T.AnalyzeResponse>(`/courses/${id}/analyze`),
  concepts: (id: number) => get<T.Concept[]>(`/courses/${id}/concepts`),
  concept: (id: number, cid: number) => get<T.ConceptDetail>(`/courses/${id}/concepts/${cid}`),
  ask: (id: number, question: string) => post<T.AskResponse>(`/courses/${id}/assistant/ask`, { question }),

  startSession: (course_id: number, concept_id: number) => post<T.Session>("/teachback/sessions", { course_id, concept_id }),
  session: (id: number) => get<T.SessionDetail>(`/teachback/sessions/${id}`),
  explain: (id: number, text: string) => post<T.Evaluation>(`/teachback/sessions/${id}/explanation`, { text }),
  followUp: (id: number, b: { text?: string; skipped?: boolean }) => post<T.FollowUpAnswer>(`/teachback/sessions/${id}/follow-up-answer`, b),
  transfer: (id: number) => post<T.Transfer>(`/teachback/sessions/${id}/transfer`),
  transferAnswer: (id: number, text: string) => post<unknown>(`/teachback/sessions/${id}/transfer-answer`, { text }),
  complete: (id: number) => post<T.Feedback>(`/teachback/sessions/${id}/complete`),
  feedback: (id: number) => get<T.Feedback>(`/teachback/sessions/${id}/feedback`),

  path: (id: number) => get<T.PathItem[]>(`/courses/${id}/learning-path`),
  progress: (id: number) => get<T.Progress>(`/courses/${id}/progress`),
  analysis: (id: number) => get<T.Analysis>(`/courses/${id}/analysis`),
};
