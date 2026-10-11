# Responsible AI

- **Fairness:** no gender, ethnicity, religion or tribe fields exist on students (enforced by a test). Preferred language only changes output language; it is never a feature in gap or recommendation logic.
- **Explainability:** gaps and groups use fixed, documented thresholds (struggling < 50%, strong >= 65%) and each group states its reason. Recommendations walk topic prerequisites deterministically. No LLM decides who is struggling.
- **Human oversight:** AI interventions start as drafts; teachers approve or reject with a note.
- **Safety:** prompts forbid diagnosing mental health or medical conditions, shaming students and inventing curriculum facts.
- **Privacy / access:** role-based access; teachers see only classes they teach, parents only their children, students only themselves. AI logs store minimal metadata.
- **Honesty:** demo data is synthetic and labelled; mock AI output is labelled DEMO MODE.
- **Not built yet:** the student risk model (planned scikit-learn logistic regression). The UI does not show risk levels.
