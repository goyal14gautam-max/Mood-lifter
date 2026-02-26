from app.agents.journey_planner_agent import journey_planner_agent
from app.utils.vad import calculate_emotional_distance

PHASE_NAMES = ['Stabilize', 'Reset', 'Lift', 'Flow', 'Anchor', 'Awaken']
PHASE_COLORS = ['#667EEA', '#48BB78', '#ECC94B', '#ED64A6', '#2B6CB0', '#F56565']
PHASE_DESCRIPTIONS = {
    'Stabilize': 'Ground and acknowledge current state',
    'Reset': 'Release and let go',
    'Lift': 'Elevate and energize',
    'Flow': 'Arrive at desired emotional rhythm',
    'Anchor': 'Consolidate and sustain the new state',
    'Awaken': 'Bring clarity and forward momentum',
}


class JourneyPlannerService:
    def generate_phases(self, current: dict, target: dict, duration_minutes: int) -> dict:
        # Try LLM planner first; fallback to deterministic interpolation.
        # This method stays sync for current call-sites.
        distance = calculate_emotional_distance(current, target)
        num_phases = min(5, max(3, int(distance * 4) + 2))

        base = duration_minutes // num_phases
        durations = [base] * num_phases
        durations[0] += duration_minutes - sum(durations)

        phases = []
        for i in range(num_phases):
            p = (i + 1) / num_phases
            emotion_target = {
                'valence': round(current['valence'] + (target['valence'] - current['valence']) * p, 4),
                'arousal': round(current['arousal'] + (target['arousal'] - current['arousal']) * p, 4),
                'dominance': round(current['dominance'] + (target['dominance'] - current['dominance']) * p, 4),
            }
            name = PHASE_NAMES[i]
            phases.append(
                {
                    'phase_number': i + 1,
                    'name': name,
                    'description': PHASE_DESCRIPTIONS[name],
                    'color': PHASE_COLORS[i],
                    'duration_minutes': durations[i],
                    'emotion_target': emotion_target,
                }
            )

        return {
            'phases': phases,
            'reasoning': 'Phases are generated as a smooth VAD interpolation from current to target state.',
        }

    async def generate_phases_async(self, current: dict, target: dict, duration_minutes: int) -> dict:
        planned = await journey_planner_agent.plan(current, target)
        if planned and isinstance(planned.get('phases'), list):
            phases = planned['phases'][:5]
            if len(phases) >= 3:
                mins = max(duration_minutes // len(phases), 1)
                for i, phase in enumerate(phases, 1):
                    phase['phase_number'] = i
                    phase.setdefault('color', PHASE_COLORS[min(i - 1, len(PHASE_COLORS) - 1)])
                    phase.setdefault('description', 'Move steadily toward target emotional state')
                    phase['duration_minutes'] = int(phase.get('duration_minutes') or mins)
                delta = duration_minutes - sum(int(p['duration_minutes']) for p in phases)
                phases[0]['duration_minutes'] += delta
                return {'phases': phases, 'reasoning': planned.get('reasoning', 'LLM-generated path')}
        return self.generate_phases(current, target, duration_minutes)


journey_planner_service = JourneyPlannerService()
