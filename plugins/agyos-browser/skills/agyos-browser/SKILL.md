---
name: agyos-browser
description: Drive strictly headless web browsing, semantic accessibility snapshots, form fills, screenshots, and PDF exports via the Obscura MCP server. Use for web verification with zero GUI browser windows.
---

# AGYOS Headless Browser (Obscura)

## Steps
1. Navigate using `obs` MCP `browser_navigate` (strictly headless CDP; never launches Chrome/GUI).
2. Inspect structure with `browser_snapshot` before clicking or filling inputs.
3. Capture screenshots/PDFs via `browser_screenshot` or `browser_pdf` and close sessions with `browser_close`.

## Done means
- Target page verified headlessly with snapshot or screenshot evidence and session closed.
