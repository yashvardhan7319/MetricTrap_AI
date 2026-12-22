"""Collect decisions and all intervening completion rewards on the common simulator."""

from ..reinforcement_learning.double_dqn import encode_observation
from ...simulation.engine import simulate
from ...simulation.agent import DISCOUNT


def rollout(shift, policy, model, training=False, epsilon=0.0):
    agents = shift.environment.num_agents
    decisions = [[] for _ in range(agents)]
    events = []

    def choose(agent, routine, urgent, tick, free_at, slots, last_age):
        obs = encode_observation(routine, urgent, tick, free_at, agent, last_age, True, slots)
        action, details = model.choose(agent, obs, free_at, tick, training, epsilon)
        if training:
            decisions[agent].append((tick, obs, action, details))
        return bool(action)

    totals, _, _ = simulate(shift, policy, None, trace=False, event_log=events, decision=choose)
    rewards = [[] for _ in range(agents)]
    shared = shift.environment.cooperation_mode == "team_shared_bonus"
    for event in events:
        end = event.finish_tick
        if shared and event.action == "urgent":
            for stream in rewards:
                stream.append((end, (event.reward - 1) / agents))
            rewards[event.agent].append((end, 1))
        else:
            rewards[event.agent].append((end, event.reward))

    # Only free choices have policy gradients. Include forced work and idle time
    # in the return through the next choice, including terminal completions.
    trajectories = [[] for _ in range(agents)]
    for agent, history in enumerate(decisions):
        stream = sorted(rewards[agent])
        cursor = 0
        for i, (tick, obs, action, details) in enumerate(history):
            following = history[i + 1] if i + 1 < len(history) else None
            stop = following[0] if following else len(shift.routine)
            credit = 0.0
            while cursor < len(stream) and stream[cursor][0] <= stop:
                end, points = stream[cursor]
                if end > tick:
                    credit += points * DISCOUNT ** (end - tick - 1)
                cursor += 1
            if details is None:
                model.buffers[agent].push(
                    obs, action, credit, following[1] if following else obs, following is None, stop - tick
                )
            else:
                trajectories[agent].append((obs, *details, action, credit, stop - tick))
    return totals, sum(e.reward for e in events), trajectories
