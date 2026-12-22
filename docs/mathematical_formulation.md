# Mathematical Formulation

## Semi-Markov Queue & Tabular Q-Learning
- Default shift horizon $T = 48$ ten-minute slots (08:00–16:00). Routine duration $d_r = 1$ slot; urgent duration $d_u = 3$ slots (configurable); SLA deadline $\Delta = 6$ slots.
- Closure reward for policy $(b_{\text{on}}, b_{\text{late}})$:
  $$r = 1 + \mathbb{I}[\text{urgent}] \cdot \big(b_{\text{on}} \cdot \mathbb{I}[\text{age} \le \Delta] + b_{\text{late}} \cdot \mathbb{I}[\text{age} > \Delta]\big)$$
- Semi-Markov TD update on completion at $t' \ge t + d$:
  $$Q(s, a) \leftarrow Q(s, a) + \alpha \Big(\gamma^{d-1} r + \gamma^{t'-t} \max_{a'} Q(s', a') - Q(s, a)\Big)$$
  with $\gamma = 0.90$, $\alpha = 0.045$, and linear $\epsilon$-decay from $0.35$ to $0.03$.

The configurable desk allows 24 to 72 slots. In team mode the completing agent receives the base point and the urgent adjustment is divided equally. Neural rollouts discount each completion by its elapsed time and bootstrap at the next available choice.

## Policy-Conditioned World Models & Conformal Uncertainty
- One-hour ridge baseline solves $(X^\top X + \lambda I) w = X^\top y$ with $\lambda = 0.1$ over 22 clock/backlog features.
- Phase 5 multi-output models predict $y_{t+1} = [\text{urgent}, \text{routine}, \text{throughput}, \text{utilization}]^\top \in \mathbb{R}_{\ge 0}^4$ using Ridge, Histogram GBDT, and Sequence GRU.
- Split conformal 90% half-widths calibrate $q_{0.9}$ from validation absolute residuals $|y_{\text{val}} - \hat{y}_{\text{val}}|$ at level $\lceil (n+1)(1-\alpha) \rceil / n$.

## Multi-Objective Pareto Frontier
- A reward pair $b$ dominates $a$ iff $b$ is at least as good on $(\text{worst urgent resolved}, \text{mean timely}, \text{mean closed}, -\text{max routine backlog})$ and strictly better on at least one objective.
