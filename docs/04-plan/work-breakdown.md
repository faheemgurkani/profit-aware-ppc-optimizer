# Work breakdown and dependencies

## 1. Workstreams and owners

The owners below are **suggestions** for the team to confirm or swap at kick-off (T-X1b). Each workstream has a lead and a reviewer from another workstream.

| Workstream | Scope | Lead (to confirm) | Reviewer (to confirm) |
|---|---|---|---|
| **WS-A** Data, simulator, forecasting | T-A1..T-A11, T-C6 (shared) | _team to decide_ | _team to decide_ |
| **WS-B** NLP relevance, annotation, literature | T-B1..T-B7, T-X2 | _team to decide_ | _team to decide_ |
| **WS-C** Decision engine, evaluation, dashboard, integration | T-C1..T-C11 | _team to decide_ | _team to decide_ |
| **Shared** | T-X0..T-X5, T-B6 annotation (all three label) | all | — |

Balance check: WS-A has the most tasks on the M1–M2 critical path, WS-C is heaviest in M3–M4, and WS-B frees up after M2, so WS-B should then help with the dashboard (T-C9) and the report (T-X3).

## 2. Dependency graph (critical path highlighted in red)

```mermaid
flowchart TD
    X0[T-X0 bootstrap] --> X1[T-X1 GitHub]
    X1 --> A1[T-A1 ESCI]
    A1 --> A4[T-A4 simulator]
    A3[T-A3 schema/adapter] --> A4
    A4 --> A5[T-A5 validation]
    A4 --> A6[T-A6 features]
    A6 --> A7[T-A7 baselines] --> A10
    A6 --> A8[T-A8 logistic]
    A6 --> A9[T-A9 LightGBM] --> A10[T-A10 uncertainty]
    A10 --> A11[T-A11 forecast eval]
    A1 --> B1[T-B1 split] --> B2[T-B2 lexical] --> B5[T-B5 eval]
    B1 --> B3[T-B3 MiniLM] --> B5
    A4 --> B6a[T-B6a pilot] --> B6[T-B6 annotation]
    B5 --> B7[T-B7 score terms]
    A6 --> B7
    C1[T-C1 economics] --> C2[T-C2 rules] --> C4
    C1 --> C3[T-C3 baselines]
    A10 --> C4[T-C4 engine]
    B7 --> C4
    C4 --> C5[T-C5 budget]
    C4 --> C6[T-C6 replay] --> C7[T-C7 policy eval] --> C8[T-C8 ablations]
    C3 --> C7
    C4 --> C9[T-C9 dashboard]
    C8 --> C10[T-C10 e2e] --> X3[T-X3 report] --> X5[T-X5 release]
    classDef critical fill:#fde2e1,stroke:#c0392b,stroke-width:2px
    class A4,A6,A9,A10,C4,C6,C7,C8,X3 critical
```

**Critical path:** T-A4 → T-A6 → T-A9 → T-A10 → T-C4 → T-C6 → T-C7 → T-C8 → T-X3. If any of these slips, raise it at the next sync.

**Decoupling tricks:**
- T-C4 can start against *EB forecasts* (T-A7), which are available early. LightGBM is swapped in later through the same `Forecast` schema.
- T-C9 starts on a mock `recommendations.parquet` that matches the schema.
- T-B7 can use TF-IDF scores first and switch to the selected scorer once T-B5 is done.

## 3. Availability (fill in at kick-off)

| Member | Unavailable dates (Dec–Jan) | Notes |
|---|---|---|
| Abdul Ahad | | |
| Abdul Wahab | | |
| Muhammad Faheem | | |
