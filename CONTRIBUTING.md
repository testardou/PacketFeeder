# Contributing

## Branches
- `main`: default branch, stable versions only. `dev` is merged into it whenever a version is
  stable.
- `dev`: integration branch. All work, the refactor included, lands here through pull requests.
- One short-lived branch per issue, created from an up-to-date `dev`
  (`git switch dev && git pull --ff-only`): `<type>/<issue number>-<topic>`,
  e.g. `fix/3-filter-packets-index` (types below).

## Issues
- One issue = one branch = one pull request.
- Every issue belongs to a milestone.
- Title: imperative, describes the outcome. Body: context, then `Done when: ...`.
- Once its pull request is merged into `dev`, the maintainer closes the issue, and the board
  moves it to **Waiting for main**. A closed issue is done in `dev`; the board status says
  whether it has reached `main`.

## Pull requests
- Target `dev`. It isn't the default branch: pick it as the base when opening the pull request.
- Title follows the commit convention below.
- Description: what changed, why, how it was tested; ends with `Closes #<issue number>`. It names
  the issue, but GitHub only closes issues on a merge into the default branch: see Issues.
- CI must be green. The maintainer merges with **rebase and merge**: every commit of the
  branch lands on `dev`, so the history keeps each step (`git log`, `git bisect`).
- Every commit therefore follows the commit convention and leaves the code working: clean
  up "wip" or "fix typo" commits before asking for the merge.
- Merge commits are only for releases (below) and for formatting-only pull requests whose
  commits are listed in `.git-blame-ignore-revs`: GitHub's rebase and merge rewrites every
  commit, so the listed hashes would no longer exist.

## Releases
- When `dev` is stable, open a pull request from `dev` to `main` and merge it with a
  **merge commit**, never a squash or a rebase: both rewrite commits and would make the
  `main` and `dev` histories diverge.
- Its description lists the issues in Waiting for main. Once it is merged, they move to Done.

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
