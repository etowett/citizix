---
name: fix-links
description: Diagnose and repair broken links in Citizix articles.
---

# fix-links

Reproduce internal failures with `make check`. For outbound URLs use the weekly report or `make link-check-external`. Distinguish rate limits and transient failures from removed pages. Verify replacement content and anchors, prefer root-relative internal paths and preserve the original meaning. Edit only requested articles. Rerun validation and list unresolved targets.
