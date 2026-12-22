---
name: agyos-skills
description: Search and load any of the 2,289 archival AGYOS skills, 148 rules, or 101 workflows on demand via MCP without bloating startup context. Use when a specialized runbook is needed.
---

# AGYOS Archival Skill Paging

## Steps
1. Search with MCP `find_skill` (`query`, optional `limit`), `rule` (`query`), or `workflow` (`query`).
2. Fetch full content JIT via MCP `get_skill` (`name`), `rule` (`fetch: true`), or `workflow` (`fetch: true`).
3. Apply only the relevant procedures; never paste entire archival catalogs into chat or files.
4. Note: 58 archival entries are marked `status: unavailable` and automatically filtered out of default searches.

## Done means
- Only the needed archival runbook(s) fetched and applied to the active task.
