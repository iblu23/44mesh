# Skill-To-System Map Validation Note

## Reproducible checks

1. Load skills from skills/skills.json.
2. Load system catalog from alien-systems/system-* directory names.
3. Validate skills/skill-to-system-map.json against skills/skill-to-system-map.schema.json.
4. Ensure each mapping entry:
   - exists for every key in skills/skills.json
   - contains only catalog systems
   - is alphabetically sorted
   - has at least one system
   - has no more than maxSystemsPerRequest systems
5. Validate fallback systems all exist in catalog.

## Schema extension guide

- Add optional per-skill metadata under details.{skill}.metadata.
- Add optional per-skill version pin under details.{skill}.systemVersions.
- Keep schemaVersion incremented for backward-compatible changes.
- For breaking changes, add oneOf blocks keyed by schemaVersion.
