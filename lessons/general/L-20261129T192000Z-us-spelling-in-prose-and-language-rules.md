---
id: L-20261129T192000Z-us-spelling-in-prose-and-language-rules
title: "Prose and language rules were written in American English; British English with British references is required"
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: Low
tags: [applies:all, phase:implementation, kind:wrong-assumption]
recorded_by: implementer
run: gen-20260919T204010Z-consonance-inverse
recorded_at: 2026-11-29T19:20:00Z
---
## Trigger
Writing any prose (reports, READMEs, plan documents, lessons, replies) or any rule about language and spelling.
## What went wrong
Spelling defaulted to American forms (for example "license" as a noun). The owner of the repositories wants prose in British English, and wants references for language rules to be British academic sources such as the Oxford English Dictionary, not American ones.
## Correction
Noun uses of "license" in README.md, PLAN.md and research/RESEARCH_LOG.md were changed to "licence". Third-party text, identifiers and quoted titles were left as written.
## Prevention rule
Write prose in British English by default. When a rule about language or spelling needs a reference, cite a British academic source (the Oxford English Dictionary or similar), never a US dictionary or style guide.
## Detection check
Run: grep -rnIiE "\b(color|behavior|organiz\w+|analyz\w+|center\w*|optimiz\w+|summariz\w+|recogniz\w+|favor\w*|license)\b" --include=*.md . | grep -v "^./LICENSE" ; read each hit, keeping verbs such as "licensed" and quoted or third-party text.
## Evidence
Corrections in README.md, PLAN.md and research/RESEARCH_LOG.md on 2026-11-29; the owner's stated requirement.
