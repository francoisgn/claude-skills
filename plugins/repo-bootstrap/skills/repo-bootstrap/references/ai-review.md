# AI review: opt-in, on the repository owner's own credential

A Claude reviewer posts one comment per PR (updated on each push): findings High / Medium / Low with `file:line`, a
failure scenario and a fix. It never approves and never pushes. `/repo-bootstrap --ai-review <mode>` writes
`.github/workflows/ai-review.yml`.

## When to use it

| Situation | Review |
|---|---|
| Public repository, 10 stars or more | CodeRabbit free reviews on its own: no AI review needed |
| Public repository under 10 stars | CodeRabbit reviews only when asked (`@coderabbitai review`): AI review instead, or both |
| Private repository | CodeRabbit free gives a summary only: AI review for line-by-line findings |
| A second reviewer from another model family | both |

## Pick the mode: who pays

| Mode (`--ai-review`) | Engine | Credential, in the repository's settings | Who pays |
|---|---|---|---|
| **`api`** (the operator's choice) | a direct call to the Messages API, in the workflow itself | keyless: variables `ANTHROPIC_FEDERATION_RULE_ID`, `ANTHROPIC_ORGANIZATION_ID`; or the secret `ANTHROPIC_API_KEY` | the owner's **API credit**, per token, Anthropic's promotional API credit included |
| `claude-code` | Belayline's reusable review (Claude Code, `claude-code-action`), pinned by commit | the same variables, or `ANTHROPIC_API_KEY` | the owner's API credit, **only if it covers Claude Code**: promotional credit does not (`400 billing_error`) |
| `subscription` | Belayline's reusable review | secret `CLAUDE_CODE_OAUTH_TOKEN` | the owner's Claude Pro / Max subscription: quota shared with their interactive use; the token expires |

**The operator's repositories use `api`**: the review spends the API credit Anthropic grants, which would otherwise
expire unused, and never the subscription. Anyone else picks the mode that matches what they pay for. The modes differ
in reach, not only in cost: `claude-code` and `subscription` let Claude Code read the repository at the PR head
(Belayline's reviewer, read-only), `api` sends the diff (60 KB at most) with the base branch's `CLAUDE.md` /
`AGENTS.md`.

Default model: `claude-sonnet-5-5` (edit `MODEL:` or `model:` in the workflow).

## Switch it on

The agent writes the workflow; the owner does the steps that touch a credential, on their own machine. The agent
never creates, reads or prints a credential.

1. `claude-code` and `subscription` only: install the Claude GitHub App on the repository
   (<https://github.com/apps/claude>). `api` needs no app: it comments as `github-actions[bot]`.
2. Store the credential in **this repository** (not the organisation, not another project):

   ```sh
   # api or claude-code, keyless (preferred: nothing stored to leak). The federation rule is created in the
   # Claude Console for this repository's GitHub OIDC subject.
   gh variable set ANTHROPIC_FEDERATION_RULE_ID -R OWNER/REPO --body fdrl_…
   gh variable set ANTHROPIC_ORGANIZATION_ID -R OWNER/REPO --body <organization uuid>

   # api or claude-code, with a key instead
   gh secret set ANTHROPIC_API_KEY -R OWNER/REPO             # paste a key from the Claude Console

   # subscription: opens a browser sign-in, prints a long-lived token
   claude setup-token
   gh secret set CLAUDE_CODE_OAUTH_TOKEN -R OWNER/REPO       # paste the token at the prompt
   ```

   A key or token also goes to the password manager (`/secrets:secret-store`), never in a file of the repository.
3. Merge the PR that adds the workflow. The next ready PR by a listed author gets a review comment.

Without a credential the job is skipped with a warning and stays green: the workflow can be merged first. With
`api`, an API error (billing, quota, outage) is a warning too, never a red PR; its token usage goes to the job summary.

## Why nobody else spends the owner's credential

| Path | Protection |
|---|---|
| The workflow file, this skill, a template, a fork | hold only the *name* of a secret or variable, never a value |
| A PR from a fork | `pull_request` (never `pull_request_target`): GitHub gives it no secret; the job is skipped too |
| A PR from this repository by someone else (collaborator, bot) | the author list in the job's `if:` (`fromJSON`, default: the owner; add the project's agent account): any other author is skipped before any call |
| A comment, a label, a re-run by a third party | no comment trigger; a re-run replays the same PR, so the same author check |
| Text in the PR trying to make the reviewer act | data inside nonce-tagged blocks; the answer is a comment only, never an approval; mentions and images in it are neutralised |
| The key or token itself | never echoed; `api` passes it to `curl` from a file deleted right after the call; rotate it if in doubt |

Someone who copies the workflow into their own repository runs it on *their* credential, stored in *their*
repository: it does not work until they set one.

## Change or stop

- Another author: edit the list in the job's `if:` (`fromJSON('["owner", "agent"]')`).
- Another mode: delete the file and re-run `/repo-bootstrap --ai-review <mode>` on a branch, then set its credential.
- Skip one PR: label `review: skip`.
- Stop: delete `.github/workflows/ai-review.yml`, then the secret or variables (`gh secret delete …`,
  `gh variable delete …`).

Belayline follow-up: once its reusable review has a Messages API engine (belayline-agentic-harness#272), `api` calls
it instead of carrying its own copy.
