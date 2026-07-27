# v0.27 Vision Identity Foundation Design

## Goal

Add a model-independent face identity foundation with immutable domain
results, replaceable embedding Provider, SQLite persistence, matching
Service, and request-scoped identity ContextVar.

## Core Models

FaceIdentity is frozen and keyword-only with `user_id`, immutable
`tuple[float, ...]` embedding, default UUID4 `identity_id`, and default
UTC-aware `created_at`.

IdentityMatch is frozen and keyword-only with optional `identity_id` and
`user_id`, confidence, default UUID4 `match_id`, and default UTC-aware
`created_at`. Confidence outside `0.0-1.0` raises:

```text
ValueError("Vision confidence must be between 0.0 and 1.0")
```

No redundant matched field is stored. A non-None user ID means success.

## Provider

VisionProvider is a Protocol:

- `extract_embedding(image: bytes) -> tuple[float, ...]`
- `compare(first, second) -> float`

MockVisionProvider normalizes each byte with `byte / 255.0`. It returns
1.0 only for exactly equal embeddings and 0.0 otherwise. It contains no
real face model or fuzzy similarity behavior.

## Store

FaceIdentityStore is a Protocol with save, get, list_identities, and
list_by_user.

SQLiteFaceIdentityStore uses the independently configured Vision
database and a single `face_identities` table. Embeddings are stored as
JSON arrays and restored as float tuples. UTC times use ISO 8601.

All queries are parameterized. List methods order by
`created_at ASC, identity_id ASC`; user listing always filters by exact
user ID.

## FaceRecognitionService

The Service depends only on FaceIdentityStore and VisionProvider. Its
threshold defaults to 0.8 and must be within `0.0-1.0`.

`register_face` extracts an embedding, creates a FaceIdentity, saves it,
and returns it. Multiple identities per user are allowed.

`identify` extracts the query embedding and compares it against Store
identities in stable order. Provider confidence is validated without
clamping. The first maximum wins. At or above threshold, the matching
identity and user are returned; below threshold, both IDs are None while
the best confidence is preserved. Empty Store returns None IDs and 0.0.

## VisionExecutionContext

VisionExecutionContext is frozen and keyword-only with only `user_id`
and validated confidence. ContextVar helpers bind, get, and token-reset
the optional current context.

FaceRecognitionService never binds the context because it does not own
a request lifecycle. A future Camera/API/Gateway entry point will bind a
successful match around its business call and reset in finally.

## Configuration

Settings adds `vision_database_path`, loaded from
`VISION_DATABASE_PATH` with default `data/vision.db`.

Tests use an isolated tmp path. Vision does not share schemas or files
with Task, Memory, Conversation, or Companion.

## Testing

- Model UUID, UTC, frozen, tuple, optional match, and confidence errors.
- Context default, token restoration, nested use, concurrency, and
  confidence errors.
- Provider Protocol substitution and deterministic Mock behavior.
- SQLite save/get, JSON tuple restoration, cross-instance persistence,
  stable ordering, and strict user isolation.
- Service registration, empty result, maximum, tie, threshold boundary,
  below-threshold result, and invalid configuration/Provider output.
- Settings default, override, and database independence.
- Full regression of Agent, Task, Memory, Conversation, and Companion.

## Boundaries

This phase does not integrate Runtime, Builder, Chat API, Agent, or
automatic context binding. It adds no ArcFace, InsightFace, ONNX
Runtime, face detection, liveness detection, multi-face tracking, or
emotion recognition.

Existing uncommitted v0.20-v0.26 work remains the baseline and is not
reset, restored, cleaned, or overwritten.
