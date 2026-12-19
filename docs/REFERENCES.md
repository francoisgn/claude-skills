# References: skill collections read for this registry

Public skill repositories read to shape these skills, what each taught, and what was taken. A line here is a
reading note, not an endorsement; re-read the source before quoting it. Harness-level comparisons (process,
review, CI) live in Belayline's [POSITIONING.md](https://github.com/francoisgn/belayline-agentic-harness/blob/master/docs/POSITIONING.md) §3;
this page keeps what matters for writing and running skills.

| Source | Read | What it is | Taken here |
|---|---|---|---|
| [anthropics/skills](https://github.com/anthropics/skills) (Apache-2.0) | 2026-12-19, commit `c82f95b` | Anthropic's example skills, the document skills, `skill-creator`; spec moved to [agentskills.io](https://agentskills.io/specification) | Frontmatter rules checked by `scripts/skill-lint.py` (name ≤ 64 kebab-case, description ≤ 1024 without `< >`, known keys, body ≤ 500 lines); progressive disclosure (`references/`, `scripts/`); "the description is the only trigger": each plugin's `evals/` holds trigger cases for the native `claude plugin eval`; one marketplace, one plugin per family |
| [mattpocock/skills](https://github.com/mattpocock/skills) (MIT) | 2026-11-15 | Small composable skills called by hand (`/grill-me`, `/tdd`, `/diagnosing-bugs`) | Small skills with one job, invoked by name; nothing copied |
| [obra/superpowers](https://github.com/obra/superpowers) (MIT) | 2026-11-18 | A development methodology as skills: brainstorm, spec, plan, subagents, TDD | The router pattern (one entry skill that hands off), used by `app-publish`; nothing copied |
| [github/spec-kit](https://github.com/github/spec-kit) (MIT) | 2026-11-18 | Spec-driven development: constitution, specify, plan, tasks, implement | Nothing: the process belongs to Belayline |
| [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) (MIT) | 2026-11-15 | One `CLAUDE.md` of four principles on LLM coding mistakes | Nothing: style rules belong to `CLAUDE.md`, not to a skill |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) (MIT) | 2026-11-15 | A prompt that makes the agent write less code | Nothing |
| [affaan-m/ECC](https://github.com/affaan-m/ECC) (MIT) | 2026-11-15 | A large toolbox of agents and skills for several harnesses | Counter-example kept in mind: many skills compete for the same trigger |
| [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | 2026-11 | A security audit packaged as a skill with its harness | The skill + script split (deterministic checks in a script the skill runs), as `readme-audit.py` and `secret-store.sh` |

README layouts read for the `readme` plugin: [inspirations.md](../plugins/readme/skills/readme-style/references/inspirations.md).

To add a source: one row, the date read (and a commit when the repository moves fast), and what was taken or why
nothing was.
