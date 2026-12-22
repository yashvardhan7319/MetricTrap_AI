# MetricTrap development instructions

Read docs/development/MetricTrap_Codex_Handoff.md in full before starting development; read README.md and docs/development/MetricTrap_Project_Context.md for the tested baseline and reproducibility commands. The handoff contains the latest user-approved product direction and distinguishes proposed features from existing functionality.

- Work incrementally in this project folder; preserve the verified baseline and tests. Do not replace it with a fresh scaffold.
- Use free, local, CPU-compatible tooling, with no mandatory paid API, LLM, cloud service or additional hardware.
- Train models from scratch. Choose algorithms by fair measured performance against simple baselines. Preserve data provenance, seed manifests, train/validation/test separation and limitations. Never fabricate or overstate results.
- Keep all code conventional, clear and maintainable, including UI, API, database, models, tests, configuration and reports.
- Use a restrained professional UI. Make all visible controls functional, prevent expensive jobs from blocking the UI, and include truthful progress, errors and empty states.
- Generate formal reports from validated experiment results; explain findings, limitations and trade-offs.
- Test each change, run relevant regression tests and performance checks, and report known limitations. Add dependencies only where justified.
- First inspect the current project and verify baseline tests. Next phase: experiment-management persistence, background jobs and configurable environment foundation. Keep the user informed; avoid changing the entire stack at once.

## Evidence and verification rules (mandatory)

- Treat source code, dataset provenance, saved run manifests, actual tool output and tests as the source of truth. Read relevant files and verify current state before asserting facts or making changes. Never invent files, endpoints, model outputs, dependencies, citations, installed versions, benchmark results, test results or completed features.
- Verify APIs and version compatibility against the installed environment or official documentation as appropriate. Do not guess library methods or silently change the agreed architecture. Ask or state assumptions when essential information is missing.
- Mark each capability as implemented and tested, implemented but unverified, or planned. Claim tests passed only after executing them successfully. If a command fails, report the failure and correct it; do not bypass real checks or claim completion.
- All live dashboard metrics and report values must come from validated experiment records. Clearly label saved reference runs, previews, forecasts, simulated observations, assumptions and uncertainty. Never substitute hardcoded demo metrics for live data or claim simulated findings prove real employee behaviour.
- For each ML algorithm, define its objective and appropriate metrics before training. Compare against meaningful simple baselines using matched workloads and fair compute budgets. Train using independent seeds, separate training/validation/test data, tune only on validation data, and evaluate held-out conditions. Record parameters, data and code versions, seed, runtime, scores, failures, uncertainty and limitations. Retain simpler methods when advanced models do not improve measured performance. No arbitrary 99-percent accuracy target or unverifiable superiority claim.
- Prefer CPU-efficient effective techniques, profiling, vectorization and background workers. Keep the UI responsive and measure performance rather than promising zero lag or zero bugs.
- Maintain requirements traceability for professional conventional UI, functional controls, frontend/backend integration, database persistence and validation, maintainable entire codebase, selected stack, ML evaluation, and formal evidence-backed reporting. Each phase must include applicable unit, integration, regression, browser workflow and numerical accuracy checks. Inspect report rendering and data consistency before calling exports complete.
- Before marking a phase complete, provide a concise acceptance summary: requirements met, evidence/tests run, measured outcomes, remaining gaps and the next phase. Do not add placeholder buttons, misleading success messages, or unexplained deviations from the handoff.
