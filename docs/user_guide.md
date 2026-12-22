# Running a study

Start the server with the [setup commands](../README.md) and open [MetricTrap AI](http://127.0.0.1:8765/). The first screen shows the saved seed-42 reference run. The menu collapses on narrow screens.

1. Open **Environment**. Choose 1 to 20 agents, 35 to 500 typical tickets and a 240 to 720 minute shift in ten-minute steps. Set skill multipliers, service durations, the urgent deadline, variability, urgent capacity and bonus sharing. Zero capacity in the UI means unrestricted.
2. Optionally import arrival timing. Paste or upload a CSV with a `slot,count` header and indices 0 to 41, or one count per row. Counts must be nonnegative integers with a positive total. Missing slots get zero weight. Choose **Validate CSV profile**, then **Use for next experiment**. The ticket setting controls demand. CSV counts control relative timing.
3. Continue to **Agent Lab** to choose seeds and training and evaluation sizes. In **Reward Designer**, review total points. A late adjustment of -2 gives an individual total of -1 including the base point. Team mode divides the urgent adjustment among all agents.
4. Review **New experiment** and choose **Queue benchmark**. **Experiment History** shows progress, cancellation, retries and completed runs. Expand **Activity log** to inspect stage changes. Choose **Open result** before starting analyses. Editing a draft leaves the loaded run unchanged.
5. In **Simulation**, select a policy, scenario and test shift. For learned policies, select a training seed. Choose **Run 2D shift simulation**, then step or play through assignments. The event inspector shows completions up to the cursor. Changing a resource limit or injecting an outage creates a what-if replay.
6. Run **Model Tournament** for additional algorithms. Under **Simulation**, select **Your policy** and a saved tournament checkpoint. Training uses the selected reward, with a separate budget from the parent benchmark.
7. Use **World Model** for forecasts, **Analytics** for simulated behavior and matched effects, **Challenger** for equal-budget stress search and **Optimizer** for feasibility. Compare saved analyses using the timestamp selector. Each view can download its result as JSON.
8. **Reports** exports the latest completed analysis of each type and forecast policy with the parent. JSON includes full study results. Narrative documents summarize them. CSV contains policy metrics. Check the selected source and seed before sharing any results.

## Small test case

Use three agents, 80 typical tickets, seed 73, one training seed, 100 training shifts, 50 test shifts and a late adjustment of -2. Apply this timing profile.

```csv
slot,count
0,4
6,8
12,14
18,22
24,10
30,6
```

The report should show three agents and custom timing. The simulation should display three agent cards and equal arrival and accounted ticket totals. Run a challenger comparison and reopen the experiment to confirm the analysis is still available. The automated browser suite exercises this case in a temporary database.
