# Companion Architecture v0.1

## Vision

Companion is an open-source modular AI companion platform.

It aims to build a long-term AI companion capable of:

- Long-term memory
- Personality
- Emotion
- Proactive interaction
- Digital avatar
- Future hardware integration

---

# Architecture

```
                User
                  │
                  ▼
        Interaction Layer
(Web / Mobile / Desktop / Robot)
                  │
                  ▼
            API Gateway
                  │
                  ▼
          Companion Core
                  │
      ┌───────────┼────────────┐
      │           │            │
      ▼           ▼            ▼
 Dialogue      Memory      Planner
      │           │            │
      ├───────────┼────────────┤
      ▼           ▼            ▼
 Personality  Emotion  Relationship
                  │
                  ▼
            Plugin System
                  │
      ┌───────────┼──────────────┐
      │           │              │
      ▼           ▼              ▼
      LLM        TTS          Vision
      │
      ▼
 Avatar / Hardware
```

---

# Layers

## Interaction Layer

Responsible for all user interfaces.

Examples:

- Web
- Mobile App
- Desktop
- Robot

---

## API Gateway

The unified entrance of Companion.

Responsibilities:

- HTTP API
- WebSocket
- Authentication
- Session Management

---

## Companion Core

The brain of the entire system.

It contains:

- Dialogue
- Memory
- Personality
- Emotion
- Planner
- Relationship

Core should NEVER depend on a specific LLM.

---

## Plugin System

Every AI capability should be implemented as a plugin.

Examples:

- DeepSeek
- Qwen
- Whisper
- CosyVoice
- Live2D

Plugins can be replaced without modifying Companion Core.

---

## Avatar Layer

Responsible only for presentation.

Examples:

- Live2D
- MuseTalk
- Unity
- Robot

Avatar should NEVER contain business logic.

---

## Hardware Layer

Responsible for communication with hardware.

Examples:

- ESP32
- MQTT
- ROS2
- Camera

Hardware is accessed through unified interfaces.

---

# Design Principles

1. Core modules must be independent.
2. Everything is replaceable.
3. Avatar is only a presentation layer.
4. Hardware is abstracted.
5. Plugin-first architecture.
6. Keep the system modular.