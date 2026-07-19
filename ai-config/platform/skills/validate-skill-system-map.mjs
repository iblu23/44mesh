/* global console, process */
import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const mapPath = path.join(root, 'skills', 'skill-to-system-map.json');
const skillsPath = path.join(root, 'skills', 'skills.json');
const systemsDir = path.join(root, 'alien-systems');
const reportPath = path.join(root, 'skills', 'skill-to-system-validation-report.json');

const map = JSON.parse(fs.readFileSync(mapPath, 'utf8'));
const skills = JSON.parse(fs.readFileSync(skillsPath, 'utf8'));
const catalog = fs
  .readdirSync(systemsDir, { withFileTypes: true })
  .filter((entry) => entry.isDirectory() && entry.name.startsWith('system-'))
  .map((entry) => entry.name)
  .sort();

const catalogSet = new Set(catalog);
const issues = [];
const max = map?.constraints?.maxSystemsPerRequest ?? 3;

const skillKeys = Object.keys(skills).sort();
for (const skill of skillKeys) {
  const mapped = map?.mappings?.[skill];
  if (!Array.isArray(mapped) || mapped.length === 0) {
    issues.push({ severity: 'high', code: 'MISSING_MAPPING', skill, message: 'Skill has no mapped systems.' });
    continue;
  }

  if (mapped.length > max) {
    issues.push({
      severity: 'medium',
      code: 'OVERLOADED_MAPPING',
      skill,
      message: `Skill maps to ${mapped.length} systems (max ${max}).`,
      remediation: 'Split skill capabilities or reduce required systems.'
    });
  }

  const sorted = [...mapped].sort();
  if (JSON.stringify(sorted) !== JSON.stringify(mapped)) {
    issues.push({ severity: 'low', code: 'UNSORTED_SYSTEMS', skill, message: 'Mapped systems must be sorted alphabetically.' });
  }

  for (const systemName of mapped) {
    if (!catalogSet.has(systemName)) {
      issues.push({
        severity: 'high',
        code: 'UNKNOWN_SYSTEM',
        skill,
        message: `Unknown system referenced: ${systemName}`,
      });
    }
  }
}

const missingFromMap = skillKeys.filter((skill) => !Object.prototype.hasOwnProperty.call(map.mappings, skill));
for (const skill of missingFromMap) {
  issues.push({ severity: 'high', code: 'MISSING_SKILL_ENTRY', skill, message: 'Skill key missing from mappings object.' });
}

const fallback = map?.constraints?.fallbackSystems ?? [];
for (const systemName of fallback) {
  if (!catalogSet.has(systemName)) {
    issues.push({ severity: 'high', code: 'INVALID_FALLBACK', message: `Fallback references unknown system ${systemName}` });
  }
}

const report = {
  schemaVersion: '1.0.0',
  generatedAt: new Date().toISOString(),
  summary: {
    skillsChecked: skillKeys.length,
    systemsInCatalog: catalog.length,
    issues: issues.length,
    pass: issues.every((issue) => issue.severity !== 'high'),
  },
  issues,
  reproduce: [
    'node skills/validate-skill-system-map.mjs',
    'node -e "import { SystemSelector } from \'./skills/system-selector.js\'; console.log(SystemSelector(\'api route validation\'));"'
  ]
};

fs.writeFileSync(reportPath, JSON.stringify(report, null, 2) + '\n', 'utf8');

console.log(JSON.stringify(report, null, 2));
if (!report.summary.pass) {
  process.exit(1);
}
