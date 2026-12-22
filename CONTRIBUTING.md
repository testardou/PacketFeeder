# Contributing

## Branches
- `main`: stable versions only. `dev` is merged into it whenever a version is stable.
- `dev`: integration branch and default branch. All work, the refactor included, lands here
  through pull requests.
- One short-lived branch per issue, created from an up-to-date `dev`
  (`git switch dev && git pull --ff-only`): `<type>/<issue number>-<topic>`,
  e.g. `fix/3-filter-packets-index` (types below).

## Issues
- One issue = one branch = one pull request.
- Every issue belongs to a milestone.
- Title: imperative, describes the outcome. Body: context, then `Done when: ...`.

## Pull requests
- Target `dev` (the default branch).
- Title follows the commit convention below: it becomes the commit message after the squash merge.
- Description: what changed, why, how it was tested; ends with `Closes #<issue number>`.
- CI must be green. The maintainer merges with **squash merge**: one commit per issue.

## Releases
- When `dev` is stable, open a pull request from `dev` to `main` and merge it with a
  **merge commit**, never a squash: a squash would make the `main` and `dev` histories diverge.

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

Example: `fix(core): raise on out-of-range index instead of replaying all packets`
