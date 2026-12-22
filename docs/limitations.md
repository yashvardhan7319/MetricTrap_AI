# Limits of the evidence

- Historical UCI 498 records supply weekday arrival timing. Urgency, service duration, staffing, deadlines, incentives, behavior and interventions are simulated. No estimates describe actual employee performance.
- Thirteen historical test profiles are reused across runs. More sampled shifts reduce Monte Carlo noise while the number of distinct historical dates stays fixed. Repeated inspection can influence later choices. The tournament adds a fixed synthetic two-wave stress case. Its results are a separate scenario check, with no external validation.
- A custom CSV supplies one timing distribution to all splits. Training and testing draw independent shifts from that same distribution. Activity is mapped onto the chosen shift and the final portion is left for clearing work.
- The simulator uses ten-minute slots, no preemption and two task types. Outages prevent new starts while existing tasks finish. Hourly forecasts cover complete hours only. Decisions see current feasibility. A negative late adjustment can discourage clearing overdue tickets.
- Forecast errors can increase under new timing conditions. Conformal coverage is empirical because hourly errors can be dependent. Matched effect intervals summarize shift variation at a fixed policy seed. A skipped late job is an operational indicator, with no inference about intent.
- Training budgets match shifts across algorithms. CPU time and the number of decisions vary. No candidate may meet the chosen constraints. Check both validation and test results and the cost in routine backlog.
- The service targets a single local user and a single worker. Large runs can take substantial time and memory. Keep it on loopback. No authentication or shared deployment is provided.
