---
name: install-project
description: "Add a project to Shinobu from a git URL: clone into projects/<name>, install once, append its registry entry. Black sheep; parent-only."
---

# Install Project

Add one project to Shinobu: clone it into `projects/<name>`, run its package install once, and append its entry to `shinobu-workspace.yaml`. All of it is done by one script. Never clone, install, or edit the registry by hand.

## Inputs

| Input | Required | Notes |
|-------|----------|-------|
| Git URL | Yes | Anything `git clone` accepts |
| Name | No | Registry key and folder name. Default: the repo name from the URL, without `.git`. Lowercase letters, digits, hyphens |

A missing URL → return the question in `open_questions` and stop.

## Run

From the workspace root:

```bash
python3 workflow-runtime/skills/install-project/scripts/add-project.py --url <url> [--name <name>]
```

The script:

1. Refuses, changing nothing, when the registry is missing (run `python3 install.py` first), the name is invalid or already registered, or `projects/<name>` exists.
2. Clones into `projects/<name>` and reads the default branch from `origin/HEAD`.
3. Picks `post_create` from the lockfile (`pnpm-lock.yaml` → `pnpm install`, `package-lock.json` → `npm install`, `yarn.lock` → `yarn install`, none → `[]`) and runs it once in the clone, so `copy: node_modules` has something to copy into new worktrees.
4. Appends the entry as text, so the registry's comments are kept: `url`, `path`, `git` (`default_branch`, `remote: origin`), the default `copy` and `gitignore` lists, and `post_create`. **No `test:` block.** It re-parses the file and restores the original bytes on any mismatch.

If anything fails after the clone, the clone is removed and the registry is left byte-identical. Exit 1 with `status: "error"` and the reason in `errors`.

## When the script errors

Do not work around it. Return its `errors` as `open_questions`: a name collision → ask for another name; a failed install → show the tail of the output and ask whether to retry or install by hand; a registry that would not parse → ask the user to check that `projects:` is the last top-level key.

## Return

```json
{
  "open_questions": [],
  "summary": "Installed demo-app: cloned to projects/demo-app (default branch main), ran pnpm install, registered without a test block. Next: black-sheep-test-setup for demo-app."
}
```

Always end the summary by suggesting `black-sheep-test-setup` for the new project: Shinobu cannot run a task there until it has a `test:` block.
