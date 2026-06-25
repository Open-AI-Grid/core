# Versioning and Release Flow

## Semantic Versioning
- Format: MAJOR.MINOR.PATCH
- MAJOR: Breaking API or protocol changes.
- MINOR: Backward-compatible features.
- PATCH: Backward-compatible bug fixes.

## Source of truth
- Project version is stored in VERSION.
- Runtime API and CLI read version from this file.
- Packaging in setup.py uses VERSION.

## Bump process
1. Run `python scripts/bump_version.py patch|minor|major`.
2. Review and edit new changelog section in CHANGELOG.md.
3. Commit version and changelog.
4. Tag release: `git tag vX.Y.Z`.
5. Push branch and tags: `git push && git push --tags`.

## Future service versioning
When backend, global-auth, and global-monitoring split into dedicated services:
- Keep repository-level version for platform releases.
- Add service-level versions under each service directory.
- Tag platform releases with vX.Y.Z and optional service tags, for example backend-v1.3.0.
