# Coexistence with Companion Plugins

AGYOS namespaces every core skill with `agyos-*` so it installs cleanly alongside other engineering plugins with **zero name collisions** and **zero duplicate global rules**.

| Plugin | Primary Responsibility | Collisions? |
| :--- | :--- | :--- |
| `agyos` | Enterprise roles, 7-step cycle, state/memory MCP, 2,289-skill JIT archive | None |
| `md` | Helium AI-SDLC skills + 5 specialized auditors | None |
| `gemini-kit` | Gemini 3.x/4.x prompt, cost, caching & low-RAM optimization | None |
| `agent-skills` | Addy Osmani SDLC workflow skills | None |
