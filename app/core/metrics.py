from __future__ import annotations

from collections import defaultdict
from threading import Lock


class MetricsStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self.requests_total = 0
        self.status_counts: dict[str, int] = defaultdict(int)
        self.endpoint_counts: dict[str, int] = defaultdict(int)
        self.endpoint_latency_ms_sum: dict[str, float] = defaultdict(float)

    def record(self, path: str, status: int, duration_ms: float) -> None:
        with self._lock:
            self.requests_total += 1
            self.status_counts[str(status)] += 1
            self.endpoint_counts[path] += 1
            self.endpoint_latency_ms_sum[path] += duration_ms

    def render_prometheus(self) -> str:
        lines = [
            "# HELP moodsong_requests_total Total HTTP requests",
            "# TYPE moodsong_requests_total counter",
            f"moodsong_requests_total {self.requests_total}",
        ]
        lines.extend(
            [
                "# HELP moodsong_http_status_total Total responses by status",
                "# TYPE moodsong_http_status_total counter",
            ]
        )
        for status, count in sorted(self.status_counts.items()):
            lines.append(f'moodsong_http_status_total{{status="{status}"}} {count}')

        lines.extend(
            [
                "# HELP moodsong_endpoint_requests_total Requests per endpoint",
                "# TYPE moodsong_endpoint_requests_total counter",
            ]
        )
        for endpoint, count in sorted(self.endpoint_counts.items()):
            lines.append(f'moodsong_endpoint_requests_total{{path="{endpoint}"}} {count}')

        lines.extend(
            [
                "# HELP moodsong_endpoint_latency_ms_sum Sum request latency per endpoint in ms",
                "# TYPE moodsong_endpoint_latency_ms_sum counter",
            ]
        )
        for endpoint, value in sorted(self.endpoint_latency_ms_sum.items()):
            lines.append(f'moodsong_endpoint_latency_ms_sum{{path="{endpoint}"}} {value:.3f}')

        return "\n".join(lines) + "\n"


metrics_store = MetricsStore()

