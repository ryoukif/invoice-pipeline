# Legacy Codex Prompt Archive

This file is retained only as implementation history. It was the original
developer prompt used to guide the WP00-WP11 build-out. The active project
state is now documented in:

- `docs/current_state.md`
- `docs/architecture.md`
- `docs/data_model.md`
- `docs/rendering_pipeline.md`
- `CONTRIBUTING.md`

For new development, use those documents instead of this legacy prompt.

## Original Intent, Condensed

- Python 3.12+
- PyQt6 UI
- SQLite storage
- Pydantic v2 domain models
- Jinja2 and LaTeX rendering
- pytest coverage
- no business logic in UI classes
- no UI or DB dependencies in the domain layer
- Decimal money calculations
- immutable finalized snapshots
- architecture prepared for later e-invoice work
- each implementation slice verified with tests or smoke checks
