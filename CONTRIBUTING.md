# Contributing

## Branches
- `main`: stable. Left untouched during the refactor; `refactor` is merged into it at the end.
- `refactor`: integration branch of the ongoing refactor. `main` stays the default branch.
- One short-lived branch per issue, created from `refactor`: `<type>/<issue number>-<topic>`,
  e.g. `fix/3-filter-packets-index` (types below).

## Issues
- One issue = one branch = one pull request.
- Every issue belongs to a milestone.
- Title: imperative, describes the outcome. Body: context, then `Done when: ...`.

## Pull requests
- Target `refactor` explicitly (`gh pr create --base refactor`): GitHub proposes `main` by default.
- Title follows the commit convention below: it becomes the commit message after the squash merge.
- Description: what changed, why, how it was tested; ends with `Closes #<issue number>`.
- CI must be green. The maintainer merges with **squash merge**: one commit per issue.
- `Closes #n` only closes issues automatically on `main`: after merging into `refactor`,
  close the issue by hand.

## Commit messages: Conventional Commits

```
type(scope): short description

Optional body: why the change was made.

Closes #3
```

- English, imperative mood ("add", not "added"), lowercase after the colon, no final period,
  72 characters max on the first line.
- Types:
  - `feat`: new feature
  - `fix`: bug fix
  - `refactor`: code change that doesn't change behaviour
  - `test`: add or fix tests
  - `docs`: documentation only
  - `ci`: CI workflows
  - `build`: dependencies, packaging
  - `chore`: other maintenance (tooling config, Claude Code config)
- Scopes: `core`, `cli`, `backend`, `frontend`, `ci`, `claude`.
- No `Co-Authored-By` trailers.

Example: `fix(core): raise on out-of-range index instead of replaying all packets`
