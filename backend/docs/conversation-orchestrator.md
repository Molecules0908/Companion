# Conversation Orchestrator v0.1


## 1. Goal

Conversation Orchestrator is the central component of Companion responsible for coordinating user interaction, memory retrieval, personality modeling, and response generation.


## 2. Responsibilities

- Receive user input
- Manage conversation context
- Retrieve relevant memory
- Apply personality configuration
- Call LLM plugins
- Coordinate avatar and hardware responses


## 3. Non-responsibilities

The orchestrator does not:

- Store permanent memory
- Implement LLM models
- Control hardware directly
- Manage user authentication


## 4. Architecture


User

↓

Conversation Orchestrator

↓

Memory / Personality / LLM / Avatar


## 5. Future Modules

- Memory System
- Personality Engine
- Emotion Engine
- Planner
- Hardware Bridge