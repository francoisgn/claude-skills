# AI review: opt-in, on the repository owner's own credential

A Claude reviewer posts one comment per ready PR head: findings High / Medium / Low with `file:line`, a failure
scenario and a fix. It never approves and never pushes. It runs Belayline's reusable workflow `ai-review.yml`;
`/repo-bootstrap --ai-review …` writes the caller, `.github/workflows/ai-review.yml`.

## When to use it

| Situation | Review |
|---|---|
| Public repository, 10 stars or more | CodeRabbit free reviews on its own: no AI review needed |
| Public repository under 10 stars | CodeRabbit reviews only when asked (`@coderabbitai review`): AI review instead, or both |
| Private repository | CodeRabbit free gives a summary only: AI review for line-by-line findings |
| A second reviewer from another model family | both |

## Pick the credential: who pays

| Mode (`--ai-review`) | Credential, in the repository's settings | Who pays | Limits |
|---|---|---|---|
| `subscription` | secret `CLAUDE_CODE_OAUTH_TOKEN` | the owner's Claude Pro / Max subscription | quota shared with the owner's interactive use; the token expires (renew it) |
| `api` | secret `ANTHROPIC_API_KEY` | the owner's API credit, per token | the credit must cover Claude Code: some promotional credit does not (`billing_error`) |
| `wif` | variables `ANTHROPIC_FEDERATION_RULE_ID`, `ANTHROPIC_ORGANIZATION_ID` | the owner's API credit, per token | no stored secret; the federation rule is set up in the Claude Console |

Default model: `claude-sonnet-5-5` (edit `model:` in the workflow).

## Switch it on

The agent writes the workflow; the owner does the steps that touch a credential, on their own machine. The agent
never creates, reads or prints a credential.

1. Install the Claude GitHub App on the repository: <https://github.com/apps/claude>.
2. Store the credential in **this repository** (not the organisation, not another project):

   ```sh
   # subscription: opens a browser sign-in, prints a long-lived token
   claude setup-token
   gh secret set CLAUDE_CODE_OAUTH_TOKEN -R OWNER/REPO       # paste the token at the prompt

   # api
   gh secret set ANTHROPIC_API_KEY -R OWNER/REPO             # paste a key from the Claude Console

   # wif (keyless)
   gh variable set ANTHROPIC_FEDERATION_RULE_ID -R OWNER/REPO --body fdrl_…
   gh variable set ANTHROPIC_ORGANIZATION_ID -R OWNER/REPO --body <organization uuid>
   ```

   Keep a copy in the password manager (`/secrets:secret-store`), never in a file of the repository.
3. Merge the PR that adds the workflow. The next ready PR by a listed author gets a review comment.

Without the credential the job is skipped with a notice and stays green: the workflow can be merged first.

## Why nobody else spends the owner's credential

| Path | Protection |
|---|---|
| The workflow file, this skill, a template, a fork | hold only the *name* of a secret or variable, never a value |
| A PR from a fork | `pull_request` (never `pull_request_target`): GitHub gives it no secret; the job is skipped too |
| A PR from this repository by someone else (collaborator, bot) | the author list in the job's `if:` (`fromJSON`, default: the owner; add the project's agent account): any other author is skipped before any call |
| A comment, a label, a re-run by a third party | no comment trigger; a re-run replays the same PR, so the same author check |
| Text in the PR trying to make the reviewer act | the reviewer is read-only on the code and can only post a comment, never approve |
| The token itself | masked in logs by GitHub; rotate it (`claude setup-token`, `gh secret set` again) if in doubt |

Someone who copies the workflow into their own repository runs it on *their* credential, stored in *their*
repository: it does not work until they set one.

## Change or stop

- Another author: edit the list in the job's `if:` (`fromJSON('["owner", "agent"]')`).
- Another credential: re-run `/repo-bootstrap --ai-review <mode>` on a branch without the file, or edit its
  `secrets:` / `with:` block, then set the new secret.
- Skip one PR: label `review: skip`.
- Stop: delete `.github/workflows/ai-review.yml`, then `gh secret delete CLAUDE_CODE_OAUTH_TOKEN -R OWNER/REPO`
  (or the API key / variables).
