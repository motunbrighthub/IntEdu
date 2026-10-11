# N-ATLAS Education Intelligence — Architecture

> Status: Phase 1 (architecture, repository, database, backend foundation).
> All demo data is **synthetic and fictional**. No real student information is used.

## 1. Requirements analysis

The product serves four roles (student, teacher, parent, admin) across three
priority modules and one foundation module:

| Module | Purpose | MVP priority |
|---|---|---|
| N-ATLAS assistant | Multilingual explanations (en / yo / ha / ig) | 1 |
| EduLine | Diagnostic → weak topics → recommendations → reassess | 2 |
| ClassPulse | Class-level gap analytics, intervention groups, risk | 3 |
| ExamGap | Question-level item analysis (foundation only) | 4 |

Cross-cutting requirements: explainable risk, teacher override of AI output,
no demographic features in any model, offline-capable student assessment (PWA),
and an AI layer that can swap a mock for a real N-ATLAS endpoint by configuration only.

## 2. Architecture risks and mitigations

| Risk | Why it matters | Mitigation |
|---|---|---|
| No public N-ATLAS API yet | Core feature depends on it | `NAtlasService` interface; `MockNAtlasService` (clearly labelled, template-based, not an LLM) and `NAtlasAPIService` selected by `NATLAS_PROVIDER` |
| LLM quality in Yoruba/Hausa/Igbo is unverified | Wrong maths or curriculum claims harm students | Maths answers and recommendations are computed deterministically; LLM output is explanatory only, carries a `generated_by` label, and is logged in `ai_interactions` for review |
| Synthetic training data | Risk model metrics would be meaningless as real-world claims | Docs and model cards state data is synthetic; metrics are reported as pipeline checks, not performance claims |
| Fairness / proxy bias | Language preference could proxy for ability | No gender/ethnicity/religion/tribe columns on `students`; `preferred_language_code` is excluded from every feature set (enforced by a test in Phase 4) |
| Offline sync duplicates | Retries can double-submit | `student_responses.client_submission_id` is unique → idempotent sync |
| Scope creep (4 portals + ML + PWA) | Quality collapses | Strict phases; one modular monolith; no microservices |
| Child data privacy | Minors' academic records | Role-scoped queries, minimal logging of AI prompts, `is_demo` flag, secrets via env |
| Teacher trust | Opaque AI is ignored | Recommendation `status` supports accept / override with note; risk factors stored as JSON explanations |

## 3. Technology stack

- **Backend:** Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, MySQL 8 (PyMySQL driver, utf8mb4), bcrypt, JWT (Phase 2)
- **ML:** scikit-learn (logistic regression / decision tree), pandas, joblib
- **Frontend (Phase 7+):** React, TypeScript, Vite, Tailwind CSS, Recharts, Workbox PWA, IndexedDB
- **Infra:** Docker Compose (db + backend now; frontend added in Phase 9/10)
- **Tests:** pytest, httpx/TestClient; Vitest + Testing Library for the frontend

## 4. Folder structure

```
natlas-education-intelligence/
├── backend/
│   ├── app/
│   │   ├── api/            # routers (health now; auth, students, ... later)
│   │   ├── core/           # config, security
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # business logic
│   │   ├── repositories/   # DB access
│   │   ├── ml/             # inference wiring
│   │   ├── ai/             # NAtlasService + prompts/
│   │   ├── database/       # session, seed
│   │   ├── utils/
│   │   └── main.py
│   ├── alembic/            # migrations
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── pytest.ini
│   └── requirements*.txt
├── frontend/               # React + TS + Vite (Phase 7+)
├── ml/                     # training scripts, data, persisted models
├── database/               # SQL notes / ER diagram
├── docs/
├── scripts/
├── tests/backend/
├── docker-compose.yml
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

## 4a. Languages

Languages are a database table (`languages`, keyed by ISO code), not
`if language == "yoruba"` branches. Adding a language = inserting a row plus a
UI translation bundle. Prompts take `language_code` as a parameter.

## 5. Database architecture

Normalised MySQL 8 (InnoDB, utf8mb4) schema, SQLAlchemy models, Alembic migration `0001`.

- **Identity:** `roles`, `users`, `schools`, `classes`, `students`, `teachers`, `parents`
- **Links:** `class_enrollments`, `teaching_assignments`, `parent_students`
- **Curriculum:** `languages`, `subjects`, `topics`, `topic_prerequisites`, `curriculum`
- **Assessment (ExamGap base):** `assessments`, `questions`, `student_responses`, `student_topic_scores`, `attendance`
- **Intelligence:** `learning_profiles`, `recommendations`, `interventions`, `risk_scores`, `ai_interactions`

Conventions: integer PKs, named constraints (Alembic-friendly), `created_at` /
`updated_at` on mutable tables, CHECK constraints for enums and ranges, indexes on
every foreign key used in joins and on common filters (class/subject/date).
Topic prerequisites (e.g. Algebra → Factorisation) drive deterministic EduLine
recommendations.

Deliberately **absent**: gender, ethnicity, religion, tribe on students.

## 6. N-ATLAS integration

```
route → service (EduLine / ClassPulse) → NAtlasService (interface)
                                          ├─ MockNAtlasService   (default, offline, templated)
                                          └─ NAtlasAPIService    (NATLAS_API_URL / KEY / MODEL)
```

Inputs: `language`, `source_language`, `target_language`, `subject`, `topic`,
`student_level`, `context`. Outputs: typed Pydantic models. Prompts live in
`backend/app/ai/prompts/` as templates. Every call is recorded in `ai_interactions`
with provider (`mock` / `api`) so mock output can never be mistaken for model output.

## 7. ML architecture

1. **Learning-gap classification** — per student×topic, features: topic score, prerequisite scores, attempts, trend → weak / not weak.
2. **Risk classification** — logistic regression / decision tree on scores, trend, attendance, failed assessments, completion; coefficients → human-readable factors.
3. **Topic performance prediction** — regression on prior topic and prerequisite scores.

Training data is synthetic until real pilot data exists; reports say so.
Deterministic rules remain the source of truth for EduLine recommendations.

## 8. Offline strategy

PWA with a service worker caching the app shell; assessments are downloaded
before use, answers saved to IndexedDB, queued with a `client_submission_id`, and
synced when online. UI states: ONLINE / OFFLINE / SYNCING. Server upserts on
`client_submission_id`, so retries are safe.

## 9. MVP boundaries

**In:** the three priority modules end to end on synthetic data, JWT auth with role checks, explainable risk, teacher override, offline student assessment, mock + pluggable N-ATLAS.

**Out (documented as future work):** real-time sync of teacher dashboards, SMS/WhatsApp delivery to parents, auto-grading of free text, real WAEC/NECO data ingestion, model retraining pipelines, multi-school tenancy hardening, speech.
