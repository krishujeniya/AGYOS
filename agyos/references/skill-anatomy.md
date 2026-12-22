# AGYOS Skill Anatomy

AGYOS combines two tiers for speed and completeness:

1. **Core Startup Skills (`skills/agyos-*/SKILL.md`)**: 14 concise `agentskills.io` workflows (~669 startup tokens total) following progressive disclosure (`name`, `description`, `Steps`, `Done means`).
2. **Archival Catalog (`data/`)**: 2,289 specialist skills (`skills-archive.json.gz`), 1,038 helper scripts/CSVs (`skills-assets.tar.gz`), 104 roles (`roles-index.json`), 148 rules (`rules-archive.json.gz`), and 101 workflows (`workflows-archive.json.gz`) — loaded strictly on demand via MCP (`find_skill`, `get_skill`, `decide`) or `bin/agyos skill <name> --with-assets`.
