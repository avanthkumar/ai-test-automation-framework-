# Changelog
All notable changes to this project. Versions follow MAJOR.MINOR.PATCH.

## 0.5.0 - System testing and maintenance
- Added system, acceptance, robustness, security, and stability tests.
- Fixed: the API returned an error (HTTP 500) when `variant` was not text.
- Fixed: `/api/run` could run in "record" mode on a changed page and overwrite good fingerprints.
- Fixed: the same uncertain repair was added to the review queue many times.
- Added maintenance tools (`python -m src.maintenance`), the version number in `/api/health`, issue templates, and Dependabot.

## 0.4.0 - Integration
- Added the REST API, browser dashboard, and SQLite database; batch scoring made healing 22 times faster.

## 0.3.0 - Unit testing
- Added unit tests for modules M2 to M7 with coverage measurement.

## 0.2.0 - Initial implementation
- Core logic for modules M1 to M7 and the demo application.

## 0.1.0 - Design
- Architecture, requirements, and repository structure.
