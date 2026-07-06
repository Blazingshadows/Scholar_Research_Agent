export type ClaimType = "performance" | "novelty" | "generalization" | "practical_impact";
export type SupportStrength = "Strong" | "Medium" | "Weak";
export type LimitationType = "explicit" | "potential";

export interface Claim {
  id: string;
  text: string;
  section: string;
  claim_type: ClaimType;
}

export interface Evidence {
  claim_id: string;
  evidence_text: string;
  source_section: string;
  support_strength: SupportStrength;
}

export interface Limitation {
  type: LimitationType;
  description: string;
  related_claim: string | null;
}

export interface ReviewerQuestion {
  question: string;
  related_claim: string | null;
}

export interface SimilarPaper {
  paper_id: string;
  title: string;
  similarity_score: number;
}

export interface WorkingMemory {
  paper_metadata: Record<string, unknown>;
  sections: Record<string, string>;
  claims: Claim[];
  evidence: Evidence[];
  limitations: Limitation[];
  questions: ReviewerQuestion[];
  similar_papers: SimilarPaper[];
  final_report: string;
}

export interface ChatMessage {
  role: string;
  content: string;
}

export interface ChatAnswer {
  answer: string;
  sources: string[];
}
