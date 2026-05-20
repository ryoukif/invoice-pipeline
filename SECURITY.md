# Security Policy

## Supported Versions

The current source release line is `0.1.x`.

## Reporting a Vulnerability

Please open a private security advisory on GitHub when the repository is
hosted there. Until then, report vulnerabilities directly to the maintainer.

Do not include personal invoice data, production SQLite databases, PDFs, or
private tax/bank information in public issues.

## Data Handling

Invoice Pipeline stores business data locally in SQLite. The default runtime
database path is ignored by Git and must not be committed or uploaded.
