# N-ATLAS integration

- Interface: `backend/app/ai/base.py` (`NAtlasService`): explanation, translation, practice questions, response analysis, teacher intervention, parent explanation.
- `MockNAtlasService` (`mock_service.py`): hand-checked English templates for a few topics. **Not a language model and does not translate.** Every response carries `provenance.generated_by = "mock"` and a notice, and the UI shows a DEMO MODE badge.
- `NAtlasAPIService` (`api_service.py`): renders prompts from `backend/app/ai/prompts/*.txt`, POSTs to `NATLAS_API_URL`, validates the JSON against typed schemas, and raises a clean error on failure (HTTP 502 to the client).
  - **Assumption:** the endpoint is OpenAI chat-completions compatible. If it is not, change `_complete()` only.
  - **Not tested against a live endpoint** (none available yet); covered by unit tests with a mocked transport.
- Switch with `NATLAS_PROVIDER=api` plus `NATLAS_API_URL`, `NATLAS_API_KEY`, `NATLAS_MODEL`.
- Every call is recorded in `ai_interactions` (feature, language, provider, latency, minimal request metadata).
- Teacher interventions are stored as `draft` and must be approved or rejected by a teacher.
