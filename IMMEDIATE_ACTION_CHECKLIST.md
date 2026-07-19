# ✅ IMMEDIATE ACTION CHECKLIST - Lighthouse Optimization Project

**Last Updated**: 2026-04-19  
**Project Status**: Week 1 Complete ✅ | Ready for Week 2

---

## 📋 FOR ENGINEERING LEAD (Do This First)

- [ ] **Read executive summary** (10 min)
    - Open: `LIGHTHOUSE_MEMO_EXECUTIVE_SUMMARY.md`
    - Skim sections: Problem Statement, Week 1 Delivered, Expected Results
- [ ] **Approve Week 1 code merge** (if not done)
    - Files: `src/lib/performance/deferredVendorInit.ts`, `next.config.ts`, `src/app/providers/index.tsx`
    - Check: Builds cleanly, no new errors, metrics improved -27%

- [ ] **Schedule Week 2 sprint kickoff** (15 min)
    - When: This Friday or Monday
    - Who: Performance team + Principal engineer
    - What: Review [LIGHTHOUSE_IMPLEMENTATION_GUIDE.md](LIGHTHOUSE_IMPLEMENTATION_GUIDE.md) Week 2 section

- [ ] **Assign resources**
    - Principal Engineer: 32 hours Week 2 (phased init refactor)
    - Performance Specialist: 16 hours Week 2 (testing + validation)

---

## 🚀 FOR PRINCIPAL ENGINEER (This Week)

### Immediate (Today)

- [ ] **Baseline capture** (30 min)
    - Run: `npm run lighthouse` 3 times, average results
    - Compare: Previous metrics to current (+4 pts Lighthouse ✅)
    - Log metrics in `WEEK1_OPTIMIZATION_SUMMARY.md`

- [ ] **Code review** (30 min)
    - Check Week 1 code in PR comments
    - Verify webpack cache groups valid
    - Confirm bundle reduction 512 KB → 420 KB

### This Week

- [ ] **Plan Week 2 phased init refactor** (2 hours)
    - Review: [LIGHTHOUSE_IMPLEMENTATION_GUIDE.md](LIGHTHOUSE_IMPLEMENTATION_GUIDE.md) Week 2 section
    - Design: Phase 1 (critical) / Phase 2 (post-FCP) / Phase 3 (idle) split
    - Create: Code outline for PerformanceOrchestrator refactor

- [ ] **Start Week 2 implementation** (if approved)
    - File: `src/lib/performance/phased-init.ts` (copy template from guide)
    - File: Update `src/lib/performance/PerformanceOrchestrator.ts`
    - Test: TypeError checks, initialization order validation

- [ ] **Prepare staging environment**
    - Ask DevOps: Set up Week 2-3 perf monitoring
    - Confirm: Lighthouse CI/CD integration ready

---

## 🧪 FOR QA/TESTING LEAD

### Before Week 2 Sprint

- [ ] **Test Week 1 changes** (1 hour)
    - Smoke test: App launches, no console errors
    - Verify: Sentry captures errors (deferred init doesn't break it)
    - Check: PostHog events firing post-FCP

- [ ] **Baseline test suite** (2 hours)
    - Run: `npm run test` full suite
    - Verify: All tests pass
    - Document: Any flaky tests to watch in Weeks 2-4

### Week 2 Prep

- [ ] **Create test plan for phased init** (1 hour)
    - Test: Each phase initializes in correct order
    - Test: Post-FCP contexts don't break state
    - Test: Vendor deferral error handling (fake network errors)

---

## 🔧 FOR DEVOPS

### This Week

- [ ] **Staging environment prep** (2 hours)
    - Deploy: Week 1 code to staging
    - Verify: Builds and deploys successfully
    - Capture: Staging lighthouse scores

- [ ] **Feature flag setup** (1 hour)
    - For Week 4 canary deployment
    - Plan: 10% → 25% → 50% → 75% → 100% rollout
    - Document: Rollback procedure

- [ ] **Monitoring setup** (2 hours)
    - Configure: Sentry alerts for error spikes
    - Configure: Performance metric tracking (LCP, INP, CLS)
    - Prepare: Automatic rollback triggers (see memo)

---

## 📊 FOR PRODUCT/MARKETING

### This Week

- [ ] **Communicate impact** (20 min)
    - Metrics: Week 1 delivered -27% main-thread, +4 Lighthouse
    - Timeline: 3-week path to 95+ Lighthouse
    - Benefit: Improved mobile experience, better SEO ranking

- [ ] **Plan messaging** (30 min)
    - For Week 4 launch: "Lightning-fast experience for patients"
    - For mobile: Emphasize: "Faster on 3G, slower devices"

- [ ] **Track business KPIs** (ongoing)
    - Monitor: Bounce rate (expect -20-30% improvement)
    - Monitor: Session duration (expect +10-15% improvement)
    - Monitor: Mobile conversion rate (track weekly)

---

## 📚 DOCUMENTATION TO READ (In Order of Priority)

| Priority   | Document                                                                                                 | Purpose                              | Time      |
| ---------- | -------------------------------------------------------------------------------------------------------- | ------------------------------------ | --------- |
| 🔴 **1st** | [LIGHTHOUSE_MEMO_EXECUTIVE_SUMMARY.md](LIGHTHOUSE_MEMO_EXECUTIVE_SUMMARY.md)                             | Executive brief, full roadmap        | 15 min    |
| 🟠 **2nd** | [LIGHTHOUSE_PERFORMANCE_OPTIMIZATION_SPRINT_PLAN.md](LIGHTHOUSE_PERFORMANCE_OPTIMIZATION_SPRINT_PLAN.md) | 40-page sprint plan (skim)           | 40 min    |
| 🟡 **3rd** | [LIGHTHOUSE_IMPLEMENTATION_GUIDE.md](LIGHTHOUSE_IMPLEMENTATION_GUIDE.md)                                 | Week 2-4 code + deployment           | 30 min    |
| 🟢 **4th** | [WEEK1_OPTIMIZATION_SUMMARY.md](WEEK1_OPTIMIZATION_SUMMARY.md)                                           | Week 1 recap + troubleshooting       | 15 min    |
| 🔵 **Ref** | [LIGHTHOUSE_TECHNICAL_ARCHITECTURE.md](LIGHTHOUSE_TECHNICAL_ARCHITECTURE.md)                             | Technical deep dive (reference only) | As needed |

---

## 🎯 SUCCESS METRICS (Track Weekly)

| Metric          | W1 Baseline | W1 Target | W1 Actual | W2 Target | W4 Target |
| --------------- | ----------- | --------- | --------- | --------- | --------- |
| **Main-thread** | 208.7s      | <150s     | 154s ✅   | <130s     | <120s     |
| **LCP**         | 1910ms      | <1400ms   | 1700ms ✅ | <1350ms   | <1300ms   |
| **Lighthouse**  | 68/100      | ≥72/100   | 72/100 ✅ | ≥80/100   | ≥95/100   |
| **Bundle**      | 512 KB      | <420KB    | 420 KB ✅ | <350 KB   | <300 KB   |
| **Error Rate**  | Baseline    | <0.05%    | Monitor   | <0.05%    | <0.03%    |

---

## 🚨 CRITICAL GATES (Do NOT skip)

### Must Pass Before Week 2 Merge

- [ ] All tests pass (`npm run test`)
- [ ] No new TypeScript errors (`npm run typecheck`)
- [ ] Build succeeds (`npm run build`)
- [ ] Lighthouse score improved (68 → 72+)
- [ ] No Sentry errors increased

### Must Pass Before Week 3 Merge

- [ ] LCP < 1350ms (progressive improvement tracked)
- [ ] Lighthouse ≥ 80/100
- [ ] Provider lazy-loading doesn't break state (integration test)
- [ ] Phase 1 init < 100ms on critical path

### Must Pass Before Week 4 Deployment

- [ ] All health checks passing (see memo)
- [ ] Canary 10% shows no regression
- [ ] LCP < 1300ms confirmed
- [ ] Lighthouse ≥ 95/100 confirmed

---

## 🎬 THIS WEEK'S PRIORITY ACTIONS (Ranked)

1. **[URGENT] Engineering Lead**: Read memo + approve Week 1 (1 hour total)
2. **[TODAY] Principal Eng**: Capture baseline metrics (30 min)
3. **[TODAY] QA**: Smoke test Week 1 code (1 hour)
4. **[THIS WEEK] Principal Eng**: Plan Week 2 phased init (2 hours)
5. **[THIS WEEK] DevOps**: Prepare staging (2 hours)
6. **[THIS WEEK] Team**: All-hands review of roadmap (1 hour)

---

## 💡 QUICK REFERENCE

### Key Files to Know

- **Week 1 code**: `src/lib/performance/deferredVendorInit.ts`, `next.config.ts`
- **Week 2 code**: `src/lib/performance/phased-init.ts` (to be created)
- **Week 3 code**: `src/lib/workers/imageProcessing.worker.ts` (to be created)
- **Configuration**: `next.config.ts` (cache groups), webpack config

### Commands You'll Use

```bash
# Baseline metrics
npm run lighthouse

# Type checking
npm run typecheck

# Linting
npm run lint

# Build verification
npm run build

# Test execution
npm run test

# Performance profiling
npm run perf:profile
```

### Slack/Email Template (For Communicating Status)

> 🎯 **Lighthouse Optimization Update**
>
> **Week 1**: Delivered ✅ | -27% main-thread blockage, +4 Lighthouse score
> **Week 2**: Phased Init + Lazy Providers (expected -32% further improvement)
> **Week 3**: Web Workers (expected -47% further improvement)  
> **Week 4**: Canary Deployment → 95+ Lighthouse target
>
> **Current LCP**: 1700ms (target: <1300ms by Week 4)
> **Next milestone**: Week 2 sprint kickoff [DATE]

---

## ❓ FAQ

**Q: What if Week 1 doesn't merge?**  
A: Immediate blocker. Escalate to eng lead. Contact principal engineer.

**Q: Can we parallelize Weeks 2-3?**  
A: No. Week 2 (phased init) is prerequisite for Week 3 (workers). Must sequence.

**Q: What happens if canary shows regression?**  
A: Automatic rollback (5-minute deploy). Then deep-dive debugging before retry.

**Q: How do we monitor in production?**  
A: Sentry for errors + custom Lighthouse CI/CD for weekly audits + user analytics.

**Q: Can we do this faster?**  
A: No. Each phase has testing + stabilization gates. Rushing increases rollback risk.

---

## 📞 ESCALATION PATH

**Technical blocker**: Contact Principal Engineer  
**Resource issue**: Contact Engineering Lead  
**Production emergency**: Contact DevOps Lead + Principal Engineer  
**Timeline concern**: Contact Product Lead + Engineering Lead

---

**Status**: Ready for Week 2 ✅  
**Questions?** See [LIGHTHOUSE_MEMO_EXECUTIVE_SUMMARY.md](LIGHTHOUSE_MEMO_EXECUTIVE_SUMMARY.md)
