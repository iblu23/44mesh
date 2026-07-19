#!/usr/bin/env node

/**
 * Phase 8 Integration Test Runner — Standalone CLI
 *
 * Usage:
 *   npx tsx alien-infrastructure/integration-test/run.ts [config-path] [output-dir]
 *
 * Example:
 *   npx tsx alien-infrastructure/integration-test/run.ts \
 *     alien-infrastructure/integration-test/examples/config.json \
 *     ./integration-test-artifacts
 */

import fs from 'node:fs';
import type { IntegrationTestConfig } from './types';
import { runIntegrationTest, archiveResults } from './index';

async function main(): Promise<void> {
    try {
        // Parse arguments
        const configPath =
            process.argv[2] || './alien-infrastructure/integration-test/examples/config.json';
        const outputDir =
            process.argv[3] || './alien-infrastructure/integration-test/examples/artifacts';

        // Load configuration
        console.log(`📖 Loading config from: ${configPath}`);
        if (!fs.existsSync(configPath)) {
            throw new Error(`Config file not found: ${configPath}`);
        }

        const configText = fs.readFileSync(configPath, 'utf-8');
        const config: IntegrationTestConfig = JSON.parse(configText);

        console.log(`✅ Config loaded: ${config.tasks.length} tasks`);
        console.log('');

        // Run test
        const startTime = Date.now();
        const results = await runIntegrationTest(config);
        const duration = (Date.now() - startTime) / 1000;

        console.log(`✅ Integration test completed in ${duration.toFixed(1)}s`);
        console.log('');

        // Archive results
        await archiveResults(config.test_id, outputDir, results, config);

        // Print summary
        console.log('\n──────────────────────────────────────────');
        console.log('📋 FINAL SUMMARY');
        console.log('──────────────────────────────────────────');
        console.log(`✅ Execution: ${results.execution_logs.length} log entries`);
        console.log(`✅ Metrics: ${results.metrics.length} task types analyzed`);
        console.log(`✅ Validation: ${results.validation_output.status.toUpperCase()}`);
        console.log(`✅ Reviewer: ${results.reviewer_assessment.verdict.toUpperCase()}`);
        console.log(`✅ Approval: ${results.final_report.sign_off_status.toUpperCase()}`);
        console.log('──────────────────────────────────────────');
        console.log('');

        // Exit with appropriate code
        const exitCode =
            results.final_report.sign_off_status === 'approved'
                ? 0
                : results.final_report.sign_off_status === 'conditional_approval'
                  ? 1
                  : 2;

        process.exit(exitCode);
    } catch (error) {
        console.error('\n❌ Integration test failed:');
        console.error(error);
        process.exit(1);
    }
}

main();
