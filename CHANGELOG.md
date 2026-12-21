# Changelog

English | [中文](CHANGELOG_CN.md)

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- **Dependencies**: `rich` was widened from `~=13.0` to `>=13,<16`, so installs
  may now resolve rich 14 or 15. CI installs from `pyproject.toml`, so the
  matrix runs against the resolved version (already verified green for rich 15
  on Dependabot's PR #9). `environment.yml` and the README dependency tables
  were updated to match, and `environment.yml`'s `mypy` floor was aligned with
  `pyproject.toml` (`>=1.11.0`).
- **Documentation system**: standardized the README and docs layout — added a
  table of contents to both READMEs, added the missing Contributing section,
  expanded the documentation index and project-structure tree, unified the
  language-switcher format across all bilingual pages, normalized headings,
  code-fence language tags, tables, and Chinese typography, renamed the
  examples READMEs to the `README.md` / `README_CN.md` convention, added a
  "Documentation Standards" section to the contributing guides, and added
  `scripts/check_docs.py` to CI and the docs deployment workflow (which now
  builds with `mkdocs build --strict`).

### Fixed

- **Documentation**: the bilingual document pairs were reconciled with each
  other and with the code — corrected the `create-domains` data-file columns,
  the scope of `--multi-tree-mode` / `--palette` / `--wait`, the multi-root
  severity (ERROR, not CRITICAL), the template counts (33 types, 34 dedicated
  subcommands), and translation drift across the README, CLI, API,
  troubleshooting and tutorial pages.
- **Examples**: the basic upload demo no longer prints a masked excerpt of the
  API key, which resolves the CodeQL `py/clear-text-logging-sensitive-data`
  alert.
- **Examples**: the API and template demos no longer poll `query_status()`
  before an export. iTOL exposes no readiness endpoint and every
  `query_status()` call performs one full SVG export, so the demos now take a
  single fixed wait, matching `ITOLAPIClient.upload_and_export()`. The basic
  upload demo also passes `poll_interval` explicitly, because that — not
  `wait_time` — sets the length of the pre-export wait.

## [1.0.3] - 2026-08-26

### Added

- **Benchmarks**: the archived template scalability results
  (`benchmarks/template_scalability_results.json`) now also carry a 50,000-leaf
  data point (manuscript Table S7 draws on it). That point is produced by an
  explicit `python benchmarks/benchmark_scalability.py --sizes 100,1000,10000,50000`
  run: the default `TREE_SIZES` is still `[100, 1_000, 10_000]`, so anything
  above 10,000 leaves remains opt-in.

### Changed

- **Validator**: duplicate tip labels are now reported as hard errors (both the
  raw-Newick pre-parse check and the parsed-tree check) instead of warnings.
  Duplicate labels silently collapse distinct leaves in set-based monophyly
  diagnostics, so such inputs must be rejected before classification.
- **API client**: retries of non-idempotent POST requests now log an explicit
  warning that the server may have already processed the previous attempt
  (`_LoggingRetry`), because iTOL batch endpoints expose no idempotency keys;
  users should check the project after a retry to see whether duplicate uploads
  were created.

## [1.0.2] - 2026-08-22

### Added

- Benchmark provenance stamping: all benchmark result JSON files now embed
  `_provenance` (`pyitol_version` + `git_commit`) via `bench_provenance()` in
  `benchmarks/_bench_utils.py`.

### Changed

- Regenerated all benchmarks (B1–B5) on the reference environment
  (Apple M5 / 32 GiB / macOS 26.6.2, Python 3.11.15); refreshed canonical
  result files under `benchmarks/`.

### Fixed

- `benchmark_itol_acceptance.py`: diagnostic re-post now uses the
  client-resolved API key (supports env-var / key-file sources) and aligns the
  zip tree filename with `treeName`, surfacing real server errors instead of a
  misleading `ERR 0: Please provide your iTOL API key`.

## [1.0.1] - 2026-08-21

### Changed

- Metadata fixes for submission: pyproject Documentation URL, CITATION.cff and
  RELEASE.md DOI records (Zenodo 22046669); version fallback synced to 1.0.1.
  No code-logic changes relative to 1.0.0.

## [1.0.0] - 2026-08-21

Initial release of PyiTOL.
