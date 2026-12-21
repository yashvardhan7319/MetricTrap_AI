# Research Methodology

1. **Data Provenance & Split**: Weekday ticket arrival timings from UCI Incident Management Process Enriched Event Log (DOI `10.24432/C57S4H`, CC BY 4.0; 141,712 events → 24,918 incidents → 64 eligible weekdays). Split chronologically into 41 train / 10 validation / 13 test date profiles to eliminate temporal leakage.
2. **Paired Counterfactual Evaluation**: Every policy is evaluated on identical shift arrivals and randomized agent turn order, estimating simulator-internal intervention effects with paired 95% confidence intervals.
3. **Fair Baseline Benchmarking**: All learned RL algorithms (`q_learning`, `double_dqn`, `ppo`, `mappo`) are trained from scratch with independent seeds and compared against fixed rules (`priority`, `fifo`, `edf`, `sjf`) under matched shift budgets.
4. **Validation-Only Selection**: Challenger stress windows, anomaly thresholds, conformal uncertainty radii, hyperparameter tuning, and Pareto incentive selection operate strictly on validation data; held-out test profiles are reserved for final measurement.
5. **Negative Results & Infeasibility**: When no candidate reward meets service constraints or when simple baselines (Urgent-first, Persistence) beat complex models, those findings are preserved and reported explicitly.
