# Timeline (2 Dec 2026 to 6 Jan 2027)

```mermaid
gantt
    title profit-aware-ppc-optimizer: SE-807 schedule
    dateFormat  YYYY-MM-DD
    axisFormat  %d %b

    section M0 Bootstrap
    Repo bootstrap (T-X0)                 :done,    x0, 2026-12-02, 1d
    GitHub + board + kick-off (T-X1)      :         x1, 2026-12-03, 2d

    section WS-A Data & forecasting
    ESCI download + loader (T-A1)         :         a1, 2026-12-05, 1d
    Schema + adapter (T-A3)               :         a3, 2026-12-05, 2d
    Simulator (T-A4)                      :         a4, after a1, 4d
    Simulator validation (T-A5)           :         a5, after a4, 1d
    Features + leakage test (T-A6)        :         a6, after a4, 2d
    Baselines + logistic (T-A7, T-A8)     :         a7, 2026-12-12, 3d
    LightGBM (T-A9)                       :         a9, after a7, 2d
    Uncertainty (T-A10)                   :         a10, after a9, 2d
    Forecast eval + freeze (T-A11)        :         a11, 2026-12-18, 3d

    section WS-B Relevance
    ESCI EDA + split (T-A2, T-B1)         :         b1, 2026-12-06, 3d
    Annotation pilot (T-B6a)              :         b6a, 2026-12-10, 2d
    TF-IDF/BM25 + MiniLM (T-B2, T-B3)     :         b2, 2026-12-12, 4d
    Eval + error analysis (T-B5)          :         b5, after b2, 3d
    300-pair annotation (T-B6)            :         b6, 2026-12-13, 6d
    Score simulator terms (T-B7)          :         b7, 2026-12-19, 2d

    section WS-C Decision & app
    Economics + rules skeleton (T-C1, C2a):         c1, 2026-12-05, 5d
    Rules + baselines (T-C2, T-C3)        :         c2, 2026-12-12, 5d
    Engine + budget (T-C4, T-C5)          :         c4, 2026-12-21, 3d
    Replay (T-C6)                         :         c6, 2026-12-22, 3d
    Policy eval + ablations (T-C7, T-C8)  :         c7, 2026-12-25, 4d
    Dashboard (T-C9)                      :         c9, 2026-12-21, 10d
    End-to-end CLI (T-C10)                :         c10, 2026-12-29, 3d

    section M5 Delivery
    Literature finalise (T-X2)            :         x2, 2026-12-26, 5d
    Final report (T-X3)                   :         x3, 2027-01-01, 5d
    Slides + demo (T-X4)                  :         x4, 2027-01-04, 2d
    Release v1.0 (T-X5)                   :milestone, x5, 2027-01-06, 0d
```

## Week view

| Week | Dates | Focus | Milestone gate (end of week) |
|---|---|---|---|
| W0 | Wed 2 to Fri 4 Dec | Bootstrap, GitHub, kick-off | **M0**: everyone runs `make test` |
| W1 | Sat 5 to Fri 11 Dec | Simulator, schema, features, ESCI split, economics | **M1**: `make simulate features` green |
| W2 | Sat 12 to Sun 20 Dec | All models, annotation | **M2**: forecasting and relevance tables; models frozen |
| W3 | Mon 21 to Mon 28 Dec | Engine, replay, ablations, dashboard start | **M3**: ablation table |
| W4 | Tue 29 Dec to Fri 1 Jan | Dashboard, integration, literature | **M4**: clean-clone demo |
| W5 | Sat 2 to Wed 6 Jan | Report, slides, release | **M5**: submission |

**Holiday note:** 25 Dec and 1 Jan fall inside W3 and W4. Each member should mark unavailable days in `work-breakdown.md` §3 at kick-off, and the board should be re-planned on the next Monday.
