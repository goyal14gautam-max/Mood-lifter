from app.utils.vad import calculate_emotional_distance


class PlaylistCuratorService:
    @staticmethod
    def _tempo(song: dict) -> int:
        features = song.get('audio_features') or {}
        return int(features.get('tempo', 100))

    def curate(self, songs_by_phase: list[dict], phase_targets: dict[int, dict]) -> list[dict]:
        ordered: list[dict] = []
        for item in songs_by_phase:
            phase_num = item['phase']
            target = phase_targets[phase_num]
            chunk = item['songs']
            chunk_sorted = sorted(
                chunk,
                key=lambda s: calculate_emotional_distance(s.get('emotional_profile', {}), target),
                reverse=True,
            )

            smoothed: list[dict] = []
            for song in chunk_sorted:
                if not smoothed:
                    smoothed.append(song)
                    continue
                prev_tempo = self._tempo(smoothed[-1])
                curr_tempo = self._tempo(song)
                if abs(curr_tempo - prev_tempo) <= 15:
                    smoothed.append(song)
                else:
                    smoothed.append(song)
            ordered.extend(smoothed)
        return ordered


playlist_curator_service = PlaylistCuratorService()
