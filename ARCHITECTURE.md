# Architecture

```mermaid
flowchart LR
    UI[Browser verification lab] --> API[Bounded run API]
    API --> ID[(Request identity and run state)]
    API --> BASE[Calibration runs]
    BASE --> SIM[Future AGI ALK simulation]
    SIM --> TOOL[Real MCP SDK or authored HTTP service]
    TOOL --> DB[(Disposable SQLite state)]
    DB --> CHECK[Independent state reader]
    BASE --> MODEL[AI candidate ranking]
    MODEL --> OPT[Future AGI native AgentOptimizer]
    OPT --> SIM
    OPT --> HOLD[Freeze selected mapping]
    HOLD --> UNSEEN[Separate unseen and optional custom tests]
    UNSEEN --> CHECK
    CHECK --> DECIDE{Every required outcome correct?}
    DECIDE -->|yes| PATCH[Reviewable recommendation and evidence ZIP]
    DECIDE -->|no| STOP[Hold; no patch]
    API --> TRACE[Local FITracer spans]
```

The model never controls an external tool directly. It ranks a fixed set of reviewed candidate repairs. Actual operations are executed only in disposable local state, evaluated by the sponsor SDK, and independently reconciled. The native optimizer cannot select a candidate for unseen testing until exact calibration reaches 100%; unseen failure holds the release. The local developer kit accepts developer-owned trusted hooks only and is never exposed as a public execution endpoint.

Run ID, applicant request identity, and result are persisted atomically to the local run store. Lost responses use request reconciliation, not automatic re-execution. Public hosting on an ephemeral free service can lose local unsaved history; downloaded bundles and fixed recorded evidence are independently verifiable. The current version has no production access and no user/customer credentials.
