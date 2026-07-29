# v0.35 Conversation Context Foundation Design

## Goal

Give Companion short-term conversational continuity by loading the current
conversation's recent messages into AgentBrain without mixing conversations or
users and without duplicating the current user message.

Long-term Memory remains independent and continues to use the v0.34 lifecycle.

## Architecture

The read dependency direction is:

```text
ConversationOrchestrator
    -> ConversationProvider
        -> ConversationService
            -> ConversationStore
```

The Orchestrator does not access a Store or database. ChatService does not cache
history, and no global variable or ContextVar stores persistent conversation
state.

## Conversation Domain Model

`ConversationMessage` gains:

```python
conversation_id: str
```

The field defaults to a UUID4 for backward-compatible direct construction.
ChatService explicitly passes one conversation ID to both the user and
assistant messages in a request.

Add an immutable keyword-only `ChatResult`:

```python
reply: str
conversation_id: str
```

ChatResult carries the effective conversation ID back to the API without
storing request state on ChatService.

## SQLite Schema and Migration

The target table is:

```text
conversation_messages
    message_id TEXT PRIMARY KEY
    conversation_id TEXT NOT NULL
    user_id TEXT NOT NULL
    role TEXT NOT NULL
    content TEXT NOT NULL
    created_at TEXT NOT NULL
```

At Store initialization, schema inspection detects whether an existing table
lacks `conversation_id`. Migration runs transactionally:

1. rename the old table;
2. create the target table with the final NOT NULL constraint;
3. copy every existing row;
4. derive a stable legacy conversation ID from its user ID;
5. drop the old table.

No existing message is discarded. Legacy messages for one user share one
stable legacy conversation; different users do not share it.

The existing user-history query remains for UI compatibility. A separate
conversation-context query adds strict filtering by both conversation ID and
user ID.

## Conversation Query Semantics

The Store query accepts:

```python
conversation_id: str
user_id: str
limit: int
exclude_message_id: str | None
```

It filters on both IDs and, when supplied, excludes the exact message ID. It
orders by:

```text
created_at DESC
message_id DESC
```

and applies the limit in SQLite. ConversationService reverses the result to
old-to-new order. `limit <= 0` returns a fresh empty list without a Store query.

## ConversationProvider

Add a Core Protocol:

```python
get_recent_messages(
    conversation_id: str,
    user_id: str,
    limit: int = 10,
    exclude_message_id: str | None = None,
) -> list[ConversationMessage]
```

`StoredConversationProvider` delegates to ConversationService. It owns no
database logic and performs no authorization inference.

Using another user's conversation ID returns no messages because the query also
requires the system-supplied user ID.

## Agent State and Context

`AgentState` gains:

```python
current_message_id: str | None = None
```

`AgentController.run` accepts the same optional argument and places it in the
state. AgentLoop remains unchanged.

`AgentContext` gains:

```python
conversation_history: list[ConversationMessage] = field(
    default_factory=list
)
```

The default preserves all existing constructors and keeps Memory unchanged.

## ChatService and API Lifecycle

ChatService accepts an optional conversation ID:

```text
caller ID present -> continue it
caller ID absent  -> generate UUID4
```

The request flow is:

```text
choose effective conversation ID
    -> save user message with that ID
    -> retain current message_id
    -> run Memory Extraction
    -> AgentController.run(
           conversation_id=effective ID,
           current_message_id=user message ID,
       )
    -> save assistant message with the same conversation ID
    -> return ChatResult(reply, conversation_id)
```

Existing Memory Extraction and failure behavior remain unchanged.

`POST /chat` accepts an optional `conversation_id` and returns both `reply` and
the effective `conversation_id`. A client that omits the ID still works, but
each request begins a new conversation.

## Orchestrator and Prompt

ConversationOrchestrator optionally receives a ConversationProvider. During
`reason()` it retrieves:

```python
provider.get_recent_messages(
    conversation_id=state.conversation_id,
    user_id=state.user_id,
    limit=10,
    exclude_message_id=state.current_message_id,
)
```

The exact current user message is excluded by ID, never by content or time
guessing.

When history exists, Prompt formatting adds:

```text
Recent Conversation:
User:
previous user message

Assistant:
previous assistant reply

Current User:
current input
```

When history is empty, the Prompt retains its previous `User Message` section
and does not add an empty Recent Conversation section.

User Memory and Recent Conversation can appear together and remain separate
sections.

## Production Assembly

`build_runtime()` creates:

```text
SQLiteConversationStore
    -> ConversationService
        -> StoredConversationProvider
            -> ConversationOrchestrator
```

`build_chat_service()` accepts an optional existing ConversationService.
Container passes `runtime.orchestrator.conversation.service`, so production uses
one Store and Service for writes and reads.

Legacy direct Builder calls that omit the Service continue to create their own
standalone ChatService dependencies.

## Frontend Lifecycle

The chat API client accepts and returns a conversation ID:

```text
first request: conversationId = null
response: save returned conversationId
later requests: send saved conversationId
```

ChatPanel stores this ID in component-local Composition API state. It is not a
global variable and does not affect the existing pending, scrolling, error, or
avatar-state behavior.

## Testing Strategy

TDD coverage includes:

- generated and explicit ConversationMessage conversation IDs;
- ChatResult immutability;
- new SQLite schema and cross-instance recovery;
- transactional migration of legacy rows without data loss;
- stable recent-N ordering;
- conversation and user isolation;
- exact current-message exclusion;
- Provider and Service delegation;
- AgentState and AgentController propagation;
- backward-compatible AgentContext construction;
- Prompt history formatting;
- empty-history Prompt compatibility;
- Memory and Conversation coexistence;
- unauthorized history absence;
- ChatService generated and continued IDs;
- matching user/assistant message IDs;
- API optional request field and response field;
- frontend request serialization and conversation ID reuse;
- two-turn `/chat` GLM Prompt containing only prior-turn history;
- backend regression, frontend regression, and frontend production build.

## Non-Goals

This stage does not implement:

- conversation summaries;
- context compression;
- embeddings;
- vector databases;
- RAG;
- persistent conversation state in ContextVar or globals.
