/**
 * Metrics Collection and Analysis
 *
 * Computes performance metrics from task execution results:
 * - Throughput, latency percentiles, error rates
 * - Resource utilization peaks and means
 * - Baseline comparisons (if available)
 */

import type { TaskResult, TaskType, PerformanceMetrics } from '../types';

interface LatencyBucket {
    min_ms: number;
    p50_ms: number;
    p95_ms: number;
    p99_ms: number;
    max_ms: number;
    mean_ms: number;
}

interface PerformanceBaseline {
    task_type: TaskType;
    latency: LatencyBucket;
    error_rate: number;
    throughput_per_second: number;
}

function percentile(values: number[], p: number): number {
    if (values.length === 0) return 0;
    const sorted = [...values].sort((a, b) => a - b);
    const index = Math.ceil((p / 100) * sorted.length) - 1;
    return sorted[Math.max(0, index)];
}

function computeLatencyBucket(latencies: number[]): LatencyBucket {
    if (latencies.length === 0) {
        return { min_ms: 0, p50_ms: 0, p95_ms: 0, p99_ms: 0, max_ms: 0, mean_ms: 0 };
    }

    const sum = latencies.reduce((a, b) => a + b, 0);
    return {
        min_ms: Math.min(...latencies),
        p50_ms: percentile(latencies, 50),
        p95_ms: percentile(latencies, 95),
        p99_ms: percentile(latencies, 99),
        max_ms: Math.max(...latencies),
        mean_ms: Math.round(sum / latencies.length),
    };
}

export class MetricsCollector {
    private baseline: Map<TaskType, PerformanceBaseline> = new Map();

    constructor() {
        // Default baselines (realistic for simulation)
        this.baseline.set('ui', {
            task_type: 'ui',
            latency: {
                min_ms: 50,
                p50_ms: 150,
                p95_ms: 300,
                p99_ms: 400,
                max_ms: 500,
                mean_ms: 180,
            },
            error_rate: 0.05,
            throughput_per_second: 20,
        });

        this.baseline.set('api', {
            task_type: 'api',
            latency: {
                min_ms: 30,
                p50_ms: 100,
                p95_ms: 250,
                p99_ms: 350,
                max_ms: 450,
                mean_ms: 120,
            },
            error_rate: 0.03,
            throughput_per_second: 50,
        });

        this.baseline.set('seo', {
            task_type: 'seo',
            latency: {
                min_ms: 100,
                p50_ms: 300,
                p95_ms: 600,
                p99_ms: 800,
                max_ms: 1000,
                mean_ms: 350,
            },
            error_rate: 0.04,
            throughput_per_second: 5,
        });
    }

    /**
     * Set custom baseline for comparison
     */
    setBaseline(baseline: PerformanceBaseline): void {
        this.baseline.set(baseline.task_type, baseline);
    }

    /**
     * Compute metrics for a task type
     */
    computeMetrics(results: TaskResult[], taskType: TaskType): PerformanceMetrics {
        const filtered = results.filter((r) => r.task_type === taskType);
        const now = new Date().toISOString();

        if (filtered.length === 0) {
            return {
                timestamp_iso: now,
                task_type: taskType,
                count: 0,
                throughput_per_second: 0,
                latency: { min_ms: 0, p50_ms: 0, p95_ms: 0, p99_ms: 0, max_ms: 0, mean_ms: 0 },
                error_rate: 0,
                resource_utilization: { memory_peak_mb: 0, cpu_mean_percent: 0 },
            };
        }

        const latencies = filtered.map((r) => r.latency_ms);
        const errors = filtered.filter((r) => r.status === 'failed' || r.status === 'error').length;
        const memories = filtered.map((r) => r.resource_usage.memory_mb);
        const cpus = filtered.map((r) => r.resource_usage.cpu_percent);

        const minTime = Math.min(...filtered.map((r) => new Date(r.started_at_iso).getTime()));
        const maxTime = Math.max(...filtered.map((r) => new Date(r.ended_at_iso).getTime()));
        const durationSec = (maxTime - minTime) / 1000;

        return {
            timestamp_iso: now,
            task_type: taskType,
            count: filtered.length,
            throughput_per_second:
                durationSec > 0 ? Math.round((filtered.length / durationSec) * 100) / 100 : 0,
            latency: computeLatencyBucket(latencies),
            error_rate: errors / filtered.length,
            resource_utilization: {
                memory_peak_mb: Math.max(...memories),
                cpu_mean_percent: Math.round(cpus.reduce((a, b) => a + b, 0) / cpus.length),
            },
        };
    }

    /**
     * Compare metrics against baseline
     */
    compareWithBaseline(metrics: PerformanceMetrics): {
        latency_regression: boolean;
        throughput_regression: boolean;
        error_rate_regression: boolean;
        regression_details: string[];
    } {
        const baseline = this.baseline.get(metrics.task_type);
        if (!baseline) {
            return {
                latency_regression: false,
                throughput_regression: false,
                error_rate_regression: false,
                regression_details: [],
            };
        }

        const details: string[] = [];

        // Latency regression: p95 exceeds baseline by >20%
        const latencyReg = metrics.latency.p95_ms > baseline.latency.p95_ms * 1.2;
        if (latencyReg) {
            details.push(
                `p95 latency ${metrics.latency.p95_ms}ms exceeds baseline ${baseline.latency.p95_ms}ms by >20%`
            );
        }

        // Throughput regression: <80% of baseline
        const throughputReg = metrics.throughput_per_second < baseline.throughput_per_second * 0.8;
        if (throughputReg) {
            details.push(
                `throughput ${metrics.throughput_per_second}/s is <80% of baseline ${baseline.throughput_per_second}/s`
            );
        }

        // Error rate regression: >150% of baseline
        const errorReg = metrics.error_rate > baseline.error_rate * 1.5;
        if (errorReg) {
            details.push(
                `error rate ${(metrics.error_rate * 100).toFixed(1)}% exceeds baseline ${(baseline.error_rate * 100).toFixed(1)}% by >50%`
            );
        }

        return {
            latency_regression: latencyReg,
            throughput_regression: throughputReg,
            error_rate_regression: errorReg,
            regression_details: details,
        };
    }

    /**
     * Export metrics as JSON-compatible object
     */
    toJSON(metrics: PerformanceMetrics): Record<string, unknown> {
        return {
            timestamp_iso: metrics.timestamp_iso,
            task_type: metrics.task_type,
            count: metrics.count,
            throughput_per_second: metrics.throughput_per_second,
            latency: {
                min_ms: metrics.latency.min_ms,
                p50_ms: metrics.latency.p50_ms,
                p95_ms: metrics.latency.p95_ms,
                p99_ms: metrics.latency.p99_ms,
                max_ms: metrics.latency.max_ms,
                mean_ms: metrics.latency.mean_ms,
            },
            error_rate: Math.round(metrics.error_rate * 10000) / 10000,
            resource_utilization: {
                memory_peak_mb: metrics.resource_utilization.memory_peak_mb,
                cpu_mean_percent: metrics.resource_utilization.cpu_mean_percent,
            },
        };
    }
}

/**
 * Export metrics as CSV row
 */
export function metricsToCSVRow(metrics: PerformanceMetrics, header = false): string {
    if (header) {
        return 'timestamp,task_type,count,throughput_per_sec,latency_min_ms,latency_p50_ms,latency_p95_ms,latency_p99_ms,latency_max_ms,latency_mean_ms,error_rate,memory_peak_mb,cpu_mean_percent';
    }

    return [
        metrics.timestamp_iso,
        metrics.task_type,
        metrics.count,
        metrics.throughput_per_second.toFixed(2),
        metrics.latency.min_ms,
        metrics.latency.p50_ms,
        metrics.latency.p95_ms,
        metrics.latency.p99_ms,
        metrics.latency.max_ms,
        metrics.latency.mean_ms,
        metrics.error_rate.toFixed(4),
        metrics.resource_utilization.memory_peak_mb,
        metrics.resource_utilization.cpu_mean_percent,
    ].join(',');
}
