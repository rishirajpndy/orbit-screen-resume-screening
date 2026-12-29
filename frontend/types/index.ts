export type UserRole = "recruiter" | "hiring_manager" | "admin";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export type JobStatus = "open" | "closed" | "archived";

export interface Job {
  id: string;
  title: string;
  department: string;
  description: string;
  mandatory_requirements: string[];
  preferred_qualifications: string[];
  automatic_disqualifiers: string[];
  status: JobStatus;
  created_by_id: string | null;
  candidate_count: number;
  created_at: string;
  updated_at: string;
}

export type CandidateStatus = "pending" | "parsing" | "screening" | "completed" | "error";
export type Decision = "Advance" | "Maybe" | "Reject";
export type Confidence = "High" | "Medium" | "Low";

export interface ScreeningResult {
  id: string;
  candidate_id: string;
  job_id: string;
  candidate_name: string;
  decision: Decision;
  effective_decision: Decision;
  score: number;
  rationale: string;
  mandatory_requirements_met: string[];
  mandatory_requirements_unmet: string[];
  preferred_qualifications_met: string[];
  concerns_or_flags: string[];
  confidence: Confidence;
  recommended_next_step: string;
  llm_provider: string | null;
  llm_model: string | null;
  raw_llm_response: string | null;
  was_repaired: boolean;
  overridden_by_id: string | null;
  override_reason: string | null;
  overridden_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Candidate {
  id: string;
  job_id: string;
  candidate_name: string | null;
  email: string | null;
  original_filename: string;
  content_type: string;
  file_size_bytes: number;
  status: CandidateStatus;
  parser_used: string | null;
  error_message: string | null;
  celery_task_id: string | null;
  has_embedding: boolean;
  screening_result: ScreeningResult | null;
  created_at: string;
  updated_at: string;
}

export interface CandidateDetail extends Candidate {
  raw_extracted_text: string | null;
  storage_key: string;
  file_sha256: string | null;
  embedding_model: string | null;
}

export interface SimilarCandidate {
  candidate_id: string;
  job_id: string;
  job_title: string | null;
  candidate_name: string | null;
  original_filename: string;
  similarity: number;
  decision: Decision | null;
  score: number | null;
  status: CandidateStatus;
}

export interface AuditLog {
  id: string;
  actor_id: string | null;
  actor_email: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  old_values: Record<string, unknown> | null;
  new_values: Record<string, unknown> | null;
  ip_address: string | null;
  timestamp: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}
