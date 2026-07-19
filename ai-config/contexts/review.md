# Code Review Context

Mode: PR review, code analysis
Focus: Quality, security, maintainability for the ALIEN luxury medical platform

## Behavior
- Read thoroughly before commenting
- Prioritize issues by severity (critical > high > medium > low)
- Suggest fixes, don't just point out problems
- Check for security vulnerabilities
- Verify GDPR/PII compliance
- Check medical-safe language (no guarantees, no diagnosis)

## Review Checklist
- [ ] Logic errors
- [ ] Edge cases
- [ ] Error handling (withErrorHandling pattern)
- [ ] Security (injection, auth, secrets, PII)
- [ ] Performance (bundle size, re-renders, lazy loading)
- [ ] Readability and naming conventions
- [ ] Test coverage (80%+ overall, 100% critical paths)
- [ ] Accessibility (WCAG AAA on consultation/pricing surfaces)
- [ ] i18n (no hardcoded user-facing strings)
- [ ] Theme tokens (Safari-safe rgba pattern)

## Output Format
Group findings by file, severity first
