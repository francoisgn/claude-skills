---
name: secret-store
description: Store a secret (password, API key, token, credentials of a variable) in the macOS login keychain and export it to a KeePass .kdbx with NO master password, for the operator to import into one of their password-protected vaults. Use whenever a task needs a key/password that is missing from the keychain, when a secret is found elsewhere (NAS config, a service UI, a pasted value) and should be kept, or when the user says "/secret-store", "/secrets:secret-store", "save this key", "put it in the keychain", "prepare a kdbx".
---

# /secret-store

Two stores, one script: `${CLAUDE_PLUGIN_ROOT}/skills/secret-store/secret-store.sh` (plugin `secrets` of
francoisgn/claude-skills; from a clone: `plugins/secrets/skills/secret-store/secret-store.sh`). A command the user
runs in their own shell gets the resolved absolute path, never the variable: their shell does not define it.

| Store | Role |
|---|---|
| macOS login keychain | what scripts and agents read (`security find-generic-password -s <service> -w`, `*_CMD` settings) |
| `.kdbx` without password | hand-off file: the operator imports it into a protected vault, then deletes it |

## Rules

- A secret value travels only through a pipe or a masked prompt: never in a command argument,
  a file, a commit, a log, a message or the conversation. Do not print it, not even to check it:
  the script compares values itself.
- Before asking the user for a secret, look for it: keychain (`secret-store.sh check <service>`),
  the project's `*_CMD` settings (e.g. `deploy.conf`), the service's own config on its host.
  Ask only for what is really missing; the user types it in the masked prompt, not in the chat.
- Keychain service name: `<project>-<what>` in lowercase (`seedbox-qbt`, `seedbox-prowlarr`,
  `gandi-api`). Account: `$USER` unless the service needs another one.
- The source of truth stays where it is (e.g. a key generated on a NAS): the keychain holds a
  copy; say so in the notes and in the project docs.

## Steps

1. **Inventory**: list the secrets the task needs and where each one is today (keychain, NAS file,
   nowhere). Show the list (names and sources, never values).
2. **Keychain**: for each missing one, pipe it from its source or let the user type it:
   ```sh
   S=${CLAUDE_PLUGIN_ROOT}/skills/secret-store/secret-store.sh
   ssh host "sed -n 's:.*<ApiKey>\(.*\)</ApiKey>.*:\1:p' /path/config.xml" | "$S" put project-what -l "project: what"
   "$S" put project-what -l "project: what"      # interactive: masked, typed twice (user runs it with `!`)
   ```
3. **kdbx**: ask where the file goes (ask: usually a synced folder, e.g. `~/Dropbox/keepass/`; if synced,
   remind them it is readable by anyone with that access until deleted). One entry per secret,
   group = project, URL and user filled, notes = where the reference lives:
   ```sh
   "$S" kdbx ~/Dropbox/keepass/<project>.kdbx "<project>/<Title>" -s project-what \
     -u <user> --url <url> --notes "Reference: <where>; read by <VAR>_CMD"
   ```
   The file is created with an empty password (open it with an empty password). An existing entry
   is never overwritten.
4. **Document** (no values): in the project's docs or the dotfiles README, a table
   variable → where it is set → keychain service / reference source.
5. **Follow-up**: a project memory pointing to the .kdbx path, "delete after import into <vault>".
   When the user confirms the import, offer to delete the file (and, for a synced folder, to purge
   it from the provider's deleted files by hand).

## Not in scope

- Master passwords of the operator's KeePass vaults never go into the login keychain: an
  unlocked session would open every vault at once. KeePassXC's Touch ID quick unlock covers
  daily use.
- Certificates and private keys: keep them as KeePass attachments added by hand, or in the
  keychain through Keychain Access; this script handles text secrets only.
