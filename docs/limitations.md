# Known Limitations & Scope Boundaries

1. **Simulated Behavior Only**: Historical UCI 498 data provides weekday arrival timing distributions only. Service durations, urgency labels, deadlines, and agent decisions are simulated and do not predict real employee responses.
2. **Managed Benchmark vs Interactive 2D Desk**: Managed SQLite runs (`POST /api/runs`) preserve the verified 2-agent baseline schema (`schema_version=1`) for exact reproducibility. Multi-agent (1–20 agents), resource-cap, skill, and perturbation exploration runs via `POST /api/simulation/replay` and the interactive 2D Simulation page.
3. **World Model OOD Degradation**: Learned dynamics models (Ridge, GBDT, GRU) can lose accuracy relative to persistence under unseen surge windows, and conformal 90% intervals lose coverage under distribution shift; therefore direct simulation is always used for policy evaluation.
4. **Infeasible Incentive Constraints**: Capacity and service durations impose hard physical limits; no bonus structure can satisfy arbitrary SLA targets across all surges. Infeasibility is reported explicitly.
5. **Local-Only Security Model**: FastAPI binds to `127.0.0.1:8765` with `TrustedHostMiddleware` and single-user local SQLite. Multi-user authentication and PostgreSQL deployment are outside local research scope.
