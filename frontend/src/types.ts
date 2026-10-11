export interface User { id: number; email: string; full_name: string; role: "student" | "teacher" | "parent" | "admin"; preferred_language_code: string; student_id: number | null }
export interface Language { code: string; name: string; native_name: string }
export interface Subject { id: number; code: string; name: string }
export interface ClassInfo { id: number; name: string; level: string; subjects: Subject[] }
export interface Meta { languages: Language[]; subjects: Subject[]; classes: ClassInfo[] }
export interface TopicStat { topic_id: number; topic: string; average_pct: number; students_assessed: number; students_struggling: number }
export interface Group { label: string; kind: string; topic_id: number | null; topic: string | null; reason: string; student_ids: number[]; student_names: string[] }
export interface LearningGaps { class_id: number; subject_id: number; total_students: number; struggling_threshold_pct: number; topics: TopicStat[]; groups: Group[]; note: string }
export interface Analytics { class_name: string; subject_name: string; total_students: number; average_pct: number | null; topics: TopicStat[]; score_distribution: { label: string; count: number }[]; demo_data: boolean }
export interface Provenance { generated_by: "mock" | "api"; model: string; language: string; notice: string }
export interface PQ { question: string; answer: string }
export interface Explanation { simple_explanation: string; key_concept: string; example: string; step_by_step: string[]; practice_question: PQ; short_answer: string; english_terms: string[] }
export interface InterventionContent { learning_objective: string; short_explanation: string; worked_example: string; classroom_activity: string; practice_questions: PQ[]; assessment: PQ[]; answer_guide: string[]; recommended_duration_minutes: number }
export interface Intervention { id: number; group_label: string; language_code: string; status: "draft" | "approved" | "rejected"; content: InterventionContent; provenance: Provenance; teacher_note: string | null }
export interface Recommendation { step: number; kind: string; topic: string | null; title: string; rationale: string }
export interface StudentGaps { topic_scores: Record<string, number>; recommendations: Recommendation[] }
export interface Child { student_id: number; name: string; level: string }
export interface ParentSummary { subject: string; overall_pct: number; strength: string; needs_support: string; summary: string; support_actions: string[]; provenance: Provenance }
