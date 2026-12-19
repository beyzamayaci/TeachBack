export type AssessmentStatus = "correct" | "partially_correct" | "incorrect" | "uncertain" | "not_mentioned";
export type Confidence = "high" | "medium" | "low" | "not_assessed";
export type ConceptState = "mastered" | "needs_review" | "misconception" | "not_started";

export interface User { id: number; email: string; full_name: string; role: string; created_at: string }
export interface TokenResponse { access_token: string; user: User }
export interface StatusCounts { mastered?: number; needs_review?: number; misconception?: number; not_started?: number }
export interface Course {
  id: number; title: string; description: string | null; created_at: string;
  material_count: number; concept_count: number; status_counts: StatusCounts;
}
export interface Material {
  id: number; course_id: number; title: string; has_file: boolean; char_count: number;
  page_count: number | null; created_at: string;
}
export interface AnalyzeResponse { concepts_created: number; concepts_existing: number; edges_created: number; truncated?: boolean }
export interface ConceptStateOut { status: ConceptState; mastery_score: number; last_assessed_at: string | null }
export interface Concept {
  id: number; course_id: number; name: string; description: string | null; difficulty: number; state: ConceptStateOut;
}
export interface ConceptLink { edge_id: number; concept_id: number; name: string; relation_type: string }
export interface ConceptDetail extends Concept { prerequisites: ConceptLink[]; dependents: ConceptLink[] }
export interface SourceOut { index: number; material_id: number; material_title: string; location: string | null; excerpt: string }
export interface AskResponse {
  answerable: boolean; answer: string; sources: SourceOut[]; related_concept_ids: number[]; suggested_concept_id: number | null;
}
export interface SourceRef { material_id: number; material_title: string; location?: string | null }
export interface ConceptResult {
  concept_id: number; concept_name: string; status: AssessmentStatus;
  student_evidence?: string | null; evidence_span?: { start: number; end: number } | null;
  expected_understanding?: string; reasoning?: string; source?: SourceRef | null;
  confidence?: Confidence; follow_up_needed?: boolean;
}
export interface FollowUp { question: string; target_concept_id: number; why_asked: string }
export interface Session {
  id: number; course_id: number; concept_id: number; concept_name: string; status: "active" | "completed";
  overall_score: number | null; summary_feedback: string | null; created_at: string; updated_at: string; prompt: string;
}
export interface SessionListItem extends Session { latest_summary: Record<string, number> }
export interface Message {
  id: number; role: string; type: string; content: string; created_at: string; concept_results: ConceptResult[] | null;
}
export interface PendingFollowUp extends FollowUp { message_id: number }
export interface SessionDetail extends Session { messages: Message[]; pending_follow_up: PendingFollowUp | null }
export interface Evaluation { message_id: number; original_explanation: string; concept_results: ConceptResult[]; follow_up: FollowUp | null }
export interface FollowUpAnswer { concept_result: ConceptResult; follow_up: FollowUp | null }
export interface Transfer { message_id: number; scenario: string; target_concept_id: number }
export interface NextMove { type: "follow_up" | "review" | "transfer" | "teachback"; label: string; concept_id?: number | null; why: string }
export interface Feedback {
  session_id: number; concept_name: string; status: "active" | "completed"; overall_score: number | null;
  summary_feedback: string; original_explanation: string; confirmed: ConceptResult[]; not_confirmed: ConceptResult[]; next_moves: NextMove[];
}
export type PathStatus = "done" | "up_next" | "unlocks_later" | "later" | "re_check_due";
export interface PathItem {
  position: number; concept_id: number; name: string; status: PathStatus;
  activity: string | null; reason: string; blocked_by: number[];
}
export interface FocusItem extends PathItem { course_id: number; course_title: string }
export interface LoopStep { step: "explain" | "clear_it_up" | "use_it_for_real"; session_id: number; concept_id: number; concept_name: string; state: "done" | "ready" | "locked" }
export interface Dashboard {
  user: User;
  pending_follow_up: { session_id: number; concept_id: number; concept_name: string; course_id: number; course_title: string } | null;
  todays_loop: LoopStep[]; focus_next: FocusItem[]; recent_sessions: SessionListItem[]; courses: Course[];
  streak_days: number; week_activity: { date: string; active: boolean }[];
}
export interface Comparison {
  concept_id: number; name: string; first_status: string; latest_status: string; first_assessed_at: string; latest_assessed_at: string;
}
export interface Progress { status_counts: StatusCounts; comparisons: Comparison[]; not_enough_evidence: { concept_id: number; name: string }[] }

export type TermStateName = "learned" | "learning" | "not_learned" | "not_sure" | "not_checked";
export interface Analysis {
  days: { date: string; assessments: number; concepts: number; learned: number }[];
  terms: { concept_id: number; name: string; state: TermStateName; last_assessed_at: string | null }[];
  active_days: number; total_assessments: number;
}

export interface ProfileData {
  university: string; department: string; year: string; semester: string;
  past_courses: { name: string; result: "passed" | "failed" }[]; share_with_community: boolean;
}
export interface Community {
  status: "no_profile" | "not_sharing" | "too_few" | "ok";
  university: string; department: string; min_students: number; students: number | null;
  struggling_terms: { term: string; course: string; students_assessed: number; struggling: number; not_learned: number; struggling_pct: number; your_state: string | null }[];
  common_courses: { name: string; students: number; examples: { term: string; struggling_pct: number | null }[]; you_have_it: boolean }[];
}
