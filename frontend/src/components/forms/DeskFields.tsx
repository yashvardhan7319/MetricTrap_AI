import type { Environment } from '../../types/config'
import { NumberField } from './NumberField'

export function DeskFields({ value, update }: { value: Environment; update: (v: Environment) => void }) {
  const count = value.num_agents ?? 2
  const skills =
    value.agent_skills ?? Array<number>(Number.isInteger(count) && count > 0 && count <= 20 ? count : 0).fill(1)
  const change = (patch: Partial<Environment>) => update({ ...value, ...patch })
  return (
    <>
      <div className="fields">
        <NumberField
          label="Agents"
          min={1}
          max={20}
          value={count}
          onChange={(n) => change({ num_agents: n, agent_skills: null })}
        />
        <NumberField
          label="Shift duration (minutes)"
          min={240}
          max={720}
          step={10}
          value={value.shift_minutes ?? 480}
          onChange={(n) => change({ shift_minutes: n })}
        />
        <NumberField
          label="Routine service (minutes)"
          min={10}
          max={30}
          step={10}
          value={value.routine_minutes ?? 10}
          onChange={(n) => change({ routine_minutes: n })}
        />
        <NumberField
          label="Urgent capacity (0 for unlimited)"
          min={0}
          max={20}
          value={value.max_concurrent_urgent ?? 0}
          onChange={(n) => change({ max_concurrent_urgent: n === 0 ? null : n })}
        />
        <label>
          Service times
          <select
            value={value.service_variability ?? 'deterministic'}
            onChange={(e) => change({ service_variability: e.target.value as Environment['service_variability'] })}
          >
            <option value="deterministic">Fixed</option>
            <option value="bounded_stochastic">Variable ±10 min for tasks ≥20 min</option>
          </select>
        </label>
        <label>
          Bonus allocation
          <select
            value={value.cooperation_mode ?? 'independent'}
            onChange={(e) => change({ cooperation_mode: e.target.value as Environment['cooperation_mode'] })}
          >
            <option value="independent">Individual</option>
            <option value="team_shared_bonus">Split across team</option>
          </select>
        </label>
      </div>
      <details>
        <summary>Agent speed multipliers</summary>
        <div className="fields">
          {skills.map((speed, index) => (
            <NumberField
              key={index}
              label={'Agent ' + (index + 1) + ' speed'}
              min={0.5}
              max={2}
              step={0.1}
              value={speed}
              onChange={(n) => change({ agent_skills: skills.map((s, i) => (i === index ? n : s)) })}
            />
          ))}
        </div>
      </details>
      <p className="note">
        {value.arrival_counts
          ? 'Custom CSV timing · Same profile across independent simulated shifts'
          : 'UCI arrival timing · Chronological train, validation and test profiles'}
      </p>
    </>
  )
}
