# EverCurrent Daily Digest — Architecture

## System Architecture

```
Slack Channels / Threads
  #mech-design · #ee-hardware · #supply-chain · #project-general
        |
        v
Slack Ingestion Service
  - Slack API poller (hourly batch)
  - fetch new messages and threads since last run
        |
        v
Message Processing Pipeline
  - clean messages (strip formatting, bots, noise)
  - group messages into threads
  - detect @mentions, emoji reactions, reply velocity
  - score urgency per thread
        |
        v
Signal Extraction
  - classify each thread: blocker / decision / risk / action item / FYI
  - tag project components: PCB · MCU · motor · battery · chassis
  - identify affected roles from authors and @mentions
  - compute cross-role blast radius
        |
        v
Project Context Engine
  - project phase: design / prototype / validation / production
  - milestones and freeze dates
  - component owners
  - dependency graph (ME ↔ EE ↔ SCM cross-impact)
        |
        v
Personalization Engine
  - role profile: ME · EE · SCM · EM · PM
  - phase × role weight matrix (what matters to whom at each phase)
  - user preferences and recent activity
  - project responsibility (who owns what component)
  - feedback loop: thumbs up/down → weight drift over time
        |
        v
Ranking + Summarization
  - score = role_w × phase_w × urgency × involvement × blast_radius
  - select top-N signals per role
  - Claude Haiku: generate one role-framed sentence per signal
  - group output: Blockers → Risks → Decisions → Actions → FYI
        |
        v
Daily Digest Delivery
  Slack DM / Email / Web Dashboard
```

## Scoring Formula

```
score = role_weight(role, signal_type)
      × phase_weight(phase, signal_type)
      × urgency
      × involvement_boost      ← 1.3× if role posted or was @mentioned
      × blast_radius           ← 1.0 + 0.1 × num_affected_roles
```

## Phase × Role Weight Matrix

|               | design | prototype | validation | production |
|---------------|--------|-----------|------------|------------|
| **blocker**   | 0.6    | **1.0**   | **1.0**    | **1.0**    |
| **risk**      | 0.7    | 0.9       | **1.0**    | **1.0**    |
| **decision**  | **1.0**| 0.8       | 0.6        | 0.5        |
| **action**    | 0.8    | **1.0**   | **1.0**    | 0.9        |
| **fyi**       | 0.5    | 0.5       | 0.4        | 0.3        |

## Role Signal Preferences

|            | blocker | risk | decision | action | fyi |
|------------|---------|------|----------|--------|-----|
| **ME**     | 1.0     | 0.8  | 0.9      | 1.0    | 0.3 |
| **EE**     | 1.0     | 0.9  | 0.8      | 1.0    | 0.4 |
| **SCM**    | 0.9     | 1.0  | 0.7      | 0.8    | 0.5 |
| **EM**     | 1.0     | 0.9  | 0.7      | 0.9    | 0.4 |
| **PM**     | 0.9     | 0.9  | 0.8      | 0.7    | 0.6 |

## File Structure

```
everCurrent/
├── mock_data.py       # realistic mock Slack threads (6 threads, 5 roles)
├── digest_engine.py   # signal extraction, scoring, ranking
├── main.py            # Claude Haiku summarization + digest output
├── requirements.txt
└── architecture.md    # this file
```

## Running

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-...
python main.py
```
