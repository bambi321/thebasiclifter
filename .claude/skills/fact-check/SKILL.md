---
name: fact-check
description: Research a topic thoroughly and fact-check The Basic Lifter narration scripts against reliable sources. Use when the user asks to fact-check, verify, source, or research a script or claim, asks "is this true / accurate", or before an episode is recorded or published. Produces a sourced research brief (research mode) or a claim-by-claim verdict report with suggested corrections (check mode).
---

# Research & fact-check

Everything said on the channel has to be factually defensible. This skill has two modes:

- **Research mode** produces an evidence brief on a topic *before* scripting.
  Output: `episodes/<ep-id>/research.md`. The write-script skill uses it.
- **Check mode** verifies every factual claim in a script.
  Output: `episodes/<ep-id>/fact-check.md`.

If the user names a script or episode, use check mode. If they name a topic, use research mode. If
they say "research and check", do research mode and then check mode.

Before starting, read `references/source-standards.md`. It sets which sources count and how much
weight each carries.

## Research mode

1. **Frame the questions.** Turn the topic into 5–12 specific questions a viewer would want answered,
   including the obvious "but what about…" objections. For example, "Is low-bar or high-bar squat
   better?" becomes: muscle activation differences, injury risk evidence, strength transfer, and
   who each one suits.
2. **Search widely, then go deep.** Use WebSearch (load it via ToolSearch if it's deferred) with
   several phrasings per question. Prefer PubMed, Google Scholar-style queries
   (`"meta-analysis" <topic>`), position stands (ACSM, NSCA, ISSN), and recognised evidence-based
   coaches who cite primary research. Read the actual pages, either directly or with the `web-fetch`
   agent. Don't rely on search snippets. For studies, at least read the abstract and record the
   design, population, n and the headline result.
3. **Look for disagreement.** For every major point, search for the counter-position on purpose
   (`<claim> criticism`, `<claim> no effect`). If the evidence is mixed, the brief says so.
4. **Write `research.md`** using the template below. Every statement carries a citation number.

```markdown
# Research brief: <topic>
_Compiled <date> · confidence key: ●●● strong · ●●○ moderate · ●○○ weak/emerging · ○○○ myth/contradicted_

## Bottom line (for the script)
3–6 sentences a viewer could take away, each with its confidence and citations.

## Key findings
### <question 1>
- Finding ... [1][3] ●●●
- Nuance / caveat ... [2]

## Common myths & how to phrase the correction
| Myth | What the evidence says | Safe wording |

## Numbers worth quoting
| Stat | Exact figure & context | Source |

## Open questions / where evidence is thin

## Sources
1. Author et al. (Year). Title. *Journal*. DOI/URL — design, n, population. Accessed <date>.
```

## Check mode

1. **Extract claims.** Go through the script line by line and list every checkable claim: numbers,
   physiology/mechanism statements, study references ("research shows…"), history, records, product
   or brand facts, and safety guidance. Also include *implied* claims (e.g. "everyone should squat
   ass-to-grass" implies it's safe and optimal for everyone). Skip pure opinion that's clearly
   framed as opinion ("I prefer…").
2. **Check each claim.** Use `research.md` if it exists, then search for anything it doesn't cover.
   Every verdict needs at least one source at tier 1–2 (see source standards), or two independent
   tier-3 sources.
3. **Assign a verdict:**
   - ✅ **Accurate**: supported as worded.
   - 🟡 **Needs nuance**: broadly right but overstated, missing a caveat, or the wrong population.
   - ❌ **Inaccurate**: contradicted by the evidence.
   - ❔ **Unverifiable**: no reliable source found. Treat this as a problem, not a pass.
   - 💬 **Opinion**: fine as long as it's worded as opinion.
4. **Suggest fixes** for every 🟡 ❌ ❔. Write replacement wording in the user's voice (see
   `channel/style-guide.md`), keep it about the same length so it reads naturally, and keep it as
   punchy as the original where the evidence allows.
5. **Safety and liability pass.** Flag anything that could reasonably lead a viewer to injure
   themselves or that reads as medical advice (rehab, supplements with health claims, dieting
   extremes, PEDs). Suggest a short on-screen or spoken caveat where it's needed.
6. **Write `fact-check.md`:**

```markdown
# Fact-check: <episode title>
_Script version checked: <git short hash or date> · <n> claims · ✅ x · 🟡 x · ❌ x · ❔ x_

## Must fix before recording
(❌ and ❔ items, and any safety flags)

## Should fix
(🟡 items)

## Claim log
| # | Script line (quote) | Verdict | Evidence | Sources | Suggested wording |

## Sources
```

7. **Don't edit `script.md` unless asked.** Afterwards, offer to apply the suggested wording. When
   applying fixes, change only the flagged lines.

## Standards

- Never fabricate a citation, DOI, author, statistic or quote. If you can't find a source, the claim
  is ❔. Saying "I couldn't verify this" is always acceptable. A fake source never is.
- Quote numbers exactly as the source gives them, with their context (population, duration,
  trained vs. untrained). "Up to 30%" isn't the same as "30%".
- Single studies, especially small or untrained-population ones, support "one study found…", not
  "science says…".
- Record the access date for every web source, since guidance and records change.
- Be blunt. The user wants accuracy, not reassurance.
