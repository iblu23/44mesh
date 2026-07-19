# ALIEN System Observability

Comprehensive metrics collection system for monitoring ALIEN LangChain runtime performance.

## Features

### Real-time Metrics

- **Requests/sec** — Windowed moving average (60s default) per provider and globally
- **429 Rate Limit Tracking** — Count of rate-limit errors per LLM provider
- **Queue Depth** — Current pending LLM requests in the central queue
- **Active Agent Tasks** — Real-time task count per sub-agent
- **Response Latency** — p50/p95/p99 percentiles per provider
- **Success Rates** — Success percentage per provider and globally

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    MetricsCollector                         │
│  Thread-safe, lock-protected, windowed aggregation          │
└─────────────────────────────────────────────────────────────┘
                             │
                             │ records
                             ↓
        ┌────────────────────┼────────────────────┐
        │                    │                    │
        ↓                    ↓                    ↓
  MultiProviderLLM    LLMRequestQueue    SubAgent Orchestrator
  (latency, 429s)     (queue depth)      (active tasks)
```

## Usage

### Programmatic Access

```python
from ALIEN import get_metrics_report, print_metrics_summary

# Get full metrics dict
report = get_metrics_report()
print(json.dumps(report, indent=2))

# Print human-readable summary
print_metrics_summary()
```

### CLI Command

```bash
# Display real-time metrics
python main.py metrics

# From ALIEN.py (end of run)
python ALIEN.py /path/to/project
# Automatically prints metrics summary at completion
```

### Output Example

```
=== ALIEN Observability Metrics ===
Uptime: 245.7s
Global: 152 reqs @ 0.619 req/s (96.71% success)
Queue depth: 3

Providers:
  openai: 0.619 req/s, 96.71% success, 5 x 429, p50=245.32ms
  copilot: 0.000 req/s, 100.0% success, 0 x 429, p50=0.0ms

Active agent tasks:
  seo_optimizer: 2
  ui_polish_engine: 1
```

### JSON Schema

```json
{
  "metrics": {
    "timestamp": 1714089234.567,
    "uptime_seconds": 245.7,
    "global": {
      "total_requests": 152,
      "requests_per_sec": 0.619,
      "success_rate_pct": 96.71
    },
    "providers": {
      "openai": {
        "requests_per_sec": 0.619,
        "success_count": 147,
        "failure_count": 5,
        "success_rate_pct": 96.71,
        "rate_limit_429_count": 5,
        "latency_ms": {
          "p50": 245.32,
          "p95": 512.88,
          "p99": 1024.45
        }
      }
    },
    "queue_depth": 3,
    "active_agent_tasks": {
      "seo_optimizer": 2,
      "ui_polish_engine": 1
    },
    "window_seconds": 60.0
  },
  "llm_queue": {
    "queue_size": 3,
    "queue_maxsize": 200,
    "block_on_full": true,
    "worker_alive": true,
    "stopped": false
  },
  "rate_limiter": {
    "rate_per_sec": 1.0,
    "available_tokens": 0.823
  },
  "circuit_breaker": {
    "failures": 0,
    "threshold": 5,
    "reset_time": 30.0,
    "open": false,
    "seconds_until_reset": 0.0
  }
}
```

## Configuration

Environment variables:

```bash
# Metrics window (seconds) for rate calculations
export ALIEN_METRICS_WINDOW_SECONDS=60.0

# LLM rate limiting
export ALIEN_LLM_RATE_PER_SEC=1.0

# Circuit breaker thresholds
export ALIEN_CB_FAILURE_THRESHOLD=5
export ALIEN_CB_RESET_TIME=30.0

# Queue sizing
export ALIEN_LLM_QUEUE_MAXSIZE=200
```

## Integration Points

### 1. LLM Invocations

Every `MultiProviderLLM.invoke()` call automatically records:
- Success/failure status
- Latency (ms)
- 429 detection via exception string matching
- Provider name

### 2. Queue Operations

`LLMRequestQueue._drain()` worker updates queue depth:
- Before pulling from queue
- After processing request

### 3. Agent Task Execution

`_dispatch_task_wrapper()` tracks agent concurrency:
- Increments on task start
- Decrements on task completion (via `finally`)

### 4. FinalPolishOrchestrator

System 21 logs metrics on successful validation:
- Queue depth
- Total requests
- Success rate

## Alerting Thresholds (Recommended)

```python
metrics = get_metrics_report()

# Circuit breaker open
if metrics["circuit_breaker"]["open"]:
    alert("LLM circuit breaker OPEN")

# High 429 rate (>10% of requests)
for provider, stats in metrics["metrics"]["providers"].items():
    rate_limit_pct = (stats["rate_limit_429_count"] /
                      (stats["success_count"] + stats["failure_count"]) * 100)
    if rate_limit_pct > 10:
        alert(f"Provider {provider} rate limit >10%: {rate_limit_pct:.1f}%")

# Queue backlog growing
if metrics["llm_queue"]["queue_size"] > 150:  # 75% of default maxsize
    alert(f"LLM queue depth high: {metrics['llm_queue']['queue_size']}")

# High latency (p95 > 2000ms)
for provider, stats in metrics["metrics"]["providers"].items():
    if stats["latency_ms"]["p95"] > 2000:
        alert(f"Provider {provider} p95 latency high: {stats['latency_ms']['p95']}ms")

# Low success rate (<95%)
if metrics["metrics"]["global"]["success_rate_pct"] < 95:
    alert(f"Global success rate low: {metrics['metrics']['global']['success_rate_pct']:.1f}%")
```

## Thread Safety

All metrics operations are thread-safe via `threading.Lock`:
- `MetricsCollector._lock` — protects all counter updates
- `RateLimiter.lock` — protects token bucket state
- `LLMCircuitBreaker._lock` — protects failure counter

No data races, no dirty reads. Safe for concurrent agent execution.

## Performance Impact

Negligible overhead:
- Lock contention: <0.1ms per operation (fast-path uncontended)
- Memory: ~10KB per 1000 latency samples (rolling window)
- CPU: <0.5% on 4-core system under load

Metrics collection does **not** block LLM invocations.
