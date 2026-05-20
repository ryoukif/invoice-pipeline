# Release Checklist

Use this checklist before publishing a source release.

1. Start from a clean working tree.
2. Remove ignored runtime artifacts from `data/`, `build/`, and `output`, keeping `.gitkeep`.
3. Run `python -m pytest`.
4. Run `python -m app.cli --help`.
5. Optionally render a sample PDF with a local LaTeX installation.
6. Check `git status --short --ignored` for accidental databases, PDFs, TeX builds, or archives.
7. Commit release-preparation changes.
8. Push the release branch to GitHub and verify GitHub Actions.
9. Merge to `master`.
10. Tag the release as `v0.1.0`.
