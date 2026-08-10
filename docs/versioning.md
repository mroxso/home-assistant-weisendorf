# Versioning and releases

The integration follows [Semantic Versioning](https://semver.org/) and starts at `0.1.0`.

## Automated release flow

The **Release Please** workflow runs after every push to `main`. It interprets [Conventional Commits](https://www.conventionalcommits.org/) and opens or updates a release pull request with:

- an updated `CHANGELOG.md`;
- the next semantic version;
- the matching `version` in `custom_components/weisendorf_dz/manifest.json`.

Merging that release pull request creates a `vX.Y.Z` Git tag and GitHub release. HACS can use those releases for upgrade selection.

Use these commit prefixes for user-facing changes:

| Commit prefix | Version change |
| --- | --- |
| `fix:` | Patch (`0.1.1`) |
| `feat:` | Minor (`0.2.0`) |
| `feat!:` or `BREAKING CHANGE:` | Major (`1.0.0`) |
| `docs:`, `test:`, `chore:` | No release by default |

## Validation

The **Validate** workflow runs on pull requests and pushes to `main`. It installs Home Assistant's Python dependencies, runs Ruff and pytest, then runs HACS validation and Hassfest.
