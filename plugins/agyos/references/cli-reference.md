# AGYOS CLI Reference (38 Commands)

All commands run from `plugins/agyos/bin/agyos`, preserve the caller's working directory, and store mutable state strictly in `PLUGIN_DATA` (`~/.local/state/agyos`).

| Group | Commands |
| :--- | :--- |
| **Core & Catalog** | `info` (`sysinfo`), `decide` (`decision`), `find` (`search`), `skill <name> [--with-assets]`, `roles`, `role`, `rule`, `workflow`, `query`, `intent`, `cached-prompt`, `toon-agent`, `toon-skill`, `toon-skills`, `toon`, `client-interview` |
| **State & Memory** | `init`, `verify`, `state` (`status`), `gate`, `compact`, `fast`, `mem` (`memory`), `checkpoint`, `workspace`, `rollback`, `diagnostics`, `ondemand`, `use`, `prune` |
| **Governance & Execution** | `benchmark`, `canary`, `privacy-audit`, `model-route`, `secure`, `council`, `cycle`, `e2e` (`pipeline`) |
| **Sibling Plugins (Auto-Discovered)** | `obscura` (`browser`), `strix` (`pentest`), `video`, `chopify`, `gemini-notebook` (`nlm`) |
