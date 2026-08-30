const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api";

import { clearSession, getSession } from "./session";

export type EvidenceState = "observed" | "inferred" | "unknown";

export type Case = {
  id: string;
  title: string;
  symptom: string;
  topology_note?: string | null;
  show_outputs?: string | null;
  severity: string;
  status: string;
  created_at?: string;
  evidence_state?: EvidenceState;
};

export type EvidenceItem = { type: "observed" | "inferred" | "unknown"; detail: string };

export type Diagnosis = {
  id: string;
  case_id: string;
  model_name?: string;
  root_cause: string;
  confidence: string;
  confidence_reason: string;
  osi_layer: string;
  concept: string;
  evidence: EvidenceItem[];
  missing_evidence: string[];
  next_command: string;
  next_command_reason: string;
  fix_steps: string[];
  verification_steps: string[];
  alternative_causes: string[];
  safety_note: string;
  created_at?: string;
};

export type RuleResult = {
  rule_name: string;
  status: "pass" | "fail";
  severity: string;
  evidence: string;
  details?: Record<string, unknown>;
};

export type ReviewRecord = {
  id?: string;
  diagnosis_id: string;
  decision: string;
  edited_root_cause?: string | null;
  edited_fix_steps?: string[] | null;
  reviewer_comment?: string;
  concept?: string;
  created_at?: string;
};

export type Verification = {
  id: string;
  case_id: string;
  verification_command: string;
  result: string;
  success: boolean;
  notes?: string | null;
  created_at?: string;
};

export type CaseDetail = Case & {
  diagnoses: Diagnosis[];
  rule_results: RuleResult[];
  reviews: ReviewRecord[];
  verifications: Verification[];
};

export type SimilarCase = { case_id: string; expected_fault: string; concept: string };

export type DiagnoseResponse = {
  case_id: string;
  diagnosis: Diagnosis;
  rule_results: RuleResult[];
  similar_cases: SimilarCase[];
  conflict: { flagged: boolean; message: string } | null;
};

export type Summary = {
  total_cases: number;
  total_diagnoses: number;
  ai_agreement_rate: number;
  review_counts: { accepted: number; edited: number; rejected: number };
  verified_fixes: number;
  conflicts: number;
  issue_type_distribution: Record<string, number>;
};

export type TimelineEvent = { ts: string; type: string; detail: string };

export type ChatMessage = { id: string; case_id: string; role: string; content: string; created_at?: string };

export type IntakeStart = { case_id: string; messages: ChatMessage[] };

export type IntakeReply = {
  case_id: string;
  done: boolean;
  messages: ChatMessage[];
  warnings?: string[];
};

export type AuthResponse = {
  token: string;
  user: { id: string; email: string; name: string };
};

export type ReferenceCase = {
  case_id: string;
  title: string;
  expected_fault: string;
  concept: string;
  severity: string;
  expected_next_command: string | null;
};

export type Profile = {
  total_cases: number;
  by_status: Record<string, number>;
  recent_cases: Case[];
};

export type AssistantReply = { answer: string };

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

type SessionCarrier = { token: string } | null;

function authSession(): SessionCarrier {
  return getSession()?.token ? { token: getSession()!.token } : null;
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  session: SessionCarrier = null,
): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (session?.token) headers.Authorization = `Bearer ${session.token}`;
  const res = await fetch(`${API_BASE}${path}`, { headers, ...options });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? JSON.stringify(body);
    } catch {
      /* non-json error body */
    }
    if (res.status === 401) clearSession();
    throw new ApiError(res.status, typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return res.json() as Promise<T>;
}

export const api = {
  login: (email: string, password: string) =>
    request<AuthResponse>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  signup: (email: string, password: string, name?: string) =>
    request<AuthResponse>("/auth/signup", { method: "POST", body: JSON.stringify({ email, password, name }) }),
  listCases: () => request<Case[]>("/cases", {}, authSession()),
  getCase: (id: string) => request<CaseDetail>(`/cases/${id}`, {}, authSession()),
  diagnose: (id: string) => request<DiagnoseResponse>(`/cases/${id}/diagnose`, { method: "POST" }, authSession()),
  review: (
    diagnosisId: string,
    decision: string,
    reviewerComment: string,
    edited_root_cause?: string,
    edited_fix_steps?: string[]
  ) =>
    request<ReviewRecord>(`/diagnoses/${diagnosisId}/review`, {
      method: "POST",
      body: JSON.stringify({
        decision,
        reviewer_comment: reviewerComment,
        edited_root_cause,
        edited_fix_steps,
      }),
    }, authSession()),
  verify: (caseId: string, body: { verification_command: string; result: string; success: boolean; notes?: string }) =>
    request<Verification>(`/cases/${caseId}/verify`, { method: "POST", body: JSON.stringify(body) }, authSession()),
  summary: () => request<Summary>("/dashboard/summary", {}, authSession()),
  timeline: (caseId: string) => request<TimelineEvent[]>(`/cases/${caseId}/timeline`, {}, authSession()),
  startIntake: () => request<IntakeStart>("/intake/start", { method: "POST" }, authSession()),
  intakeMessages: (caseId: string) => request<IntakeReply>(`/intake/${caseId}/messages`, {}, authSession()),
  sendIntake: (caseId: string, content: string) =>
    request<IntakeReply>(`/intake/${caseId}/messages`, { method: "POST", body: JSON.stringify({ content }) }, authSession()),
  myProfile: () => request<Profile>("/auth/me/profile", {}, authSession()),
  reference: () => request<ReferenceCase[]>("/reference"),
  askAssistant: (caseId: string, question: string) =>
    request<AssistantReply>(`/assistant/${caseId}/ask`, { method: "POST", body: JSON.stringify({ question }) }, authSession()),
};