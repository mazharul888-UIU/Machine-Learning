# PanicShield AI system architecture

The application uses a shared normalization function for training and local SMS classification.

```mermaid
flowchart TD
    subgraph Offline[Offline research pipeline]
        CSV[Canonical SMS CSV] --> AUDIT[Structural audit and label mapping]
        SQL[(Read-only SQLite)] -. Cross-check .-> AUDIT
        AUDIT --> SPLIT[Grouped 70/30 split]
        SPLIT --> TRAIN[4882 training messages]
        SPLIT --> TEST[2092 test messages]
        TRAIN --> TN[Shared normalize function]
        TN --> CV[Five-fold model selection]
        CV --> FIT[Refit selected model on training partition]
        FIT --> MODEL[(Frozen local model and manifest)]
        TEST -. Final evaluation after freeze .-> EVAL[Evaluation report]
        MODEL --> EVAL
    end
    subgraph Runtime[Local Streamlit application]
        SMS[Redacted SMS and optional context] --> A[analyze]
        A --> N[Shared normalize function]
        N --> P[Language routing and phishing classifier]
        MODEL --> P
        A --> R[Secret requests, SIM scams, payouts and payment notices]
        A --> C[Service claim extraction]
        A --> M[Claimed sender and receipt time]
        C --> B[Bank notice comparison]
        C --> E[Reported security-event lookup]
        M --> B
        M --> E
        REAL[(Reviewed local evidence)] --> B
        REAL --> E
        P --> O[Single verdict and relevant warnings]
        R --> O
        B --> O
        E --> D[Event context returned by analyze]
    end
```

The offline path shows the English experiment. The app also routes Bangla and Banglish text to a separate local classifier. The interface uses reviewed local evidence. Fictional records support backend tests.

The application prioritizes a secret disclosure warning. The final evaluation used the frozen model and threshold once. The app keeps SMS content in session memory.
