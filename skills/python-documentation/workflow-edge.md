# Python Documentation - Conditional Phases

Loaded only when `workflow.md` names a section here.

## Phase 3. Runtime and Entrypoints
### Goal
Find how the system is installed, started, and tested.

### Do
- determine Python version requirements
- determine install method
- identify entrypoints (`__main__.py`, `main.py`, `app.py`, `manage.py`, console scripts)
- identify API / CLI / worker / scheduler execution paths
- inspect Docker and CI for actual run/test commands
- verify the actual dependency installation or synchronization path used by development, CI/CD,
  containers, and production; for uv-managed repositories this means inspecting actual uses of
  commands such as `uv sync`, `uv run`, `uv lock`, and lockfile validation options — MUST NOT add
  these commands to project documentation unless they are verified in the repository

### Gate
- [ ] install path is known
- [ ] minimum startup path is known
- [ ] test path is known
- [ ] external runtime dependencies are visible
- [ ] a traceable dependency synchronization path is known for each operational environment; lockfile validation behavior is known, when a lockfile is used

---

## Phase 6. Configuration and Operations
### Goal
Document how behavior is controlled at runtime.

### Do
- identify env vars and settings modules
- inspect `.env`, config classes, settings loaders
- identify DB / cache / broker / external service config
- identify logging, retry, timeout, migrations, startup hooks
- identify dependency groups and optional dependencies, and how development-only dependencies
  are excluded from production
- identify lockfile ownership and update procedures, and dependency upgrade/validation procedures
- determine whether pip-compatible files (e.g. a generated `requirements.txt`) are generated for
  external systems, and whether such exports are committed to the repository or created during
  build or deployment

### Gate
- [ ] important config is listed
- [ ] secrets are not exposed
- [ ] runtime dependencies are documented
- [ ] dependency-group boundaries, lockfile ownership, and export generation are documented
      (ownership, constraints, and change impact — not complete package lists)

---

## Phase 7. Quality and Delivery
### Goal
Document how the code is verified and delivered.

### Do
- inspect tests, fixtures, `conftest.py`, markers
- inspect lint / format / typecheck setup
- inspect CI/CD and pre-commit
- identify build, publish, release, or image creation paths
- verify consistency checks between dependency declarations and lockfiles
- verify clean-environment dependency synchronization
- verify CI/CD dependency installation commands
- vulnerability or license scanning: document it only if the repository actually configures one
  (the `bandit` scan is code scanning, not dependency scanning); do not record the absence of a
  scanner as a Known Issue unless the task asks for a dependency-security review
- if any of the above cannot be confirmed, record the gap as an open question or `Known Issue`;
  MUST NOT invent a workflow

### Gate
- [ ] test strategy is documented
- [ ] CI/CD is documented
- [ ] quality tools are documented
- [ ] dependency consistency checks and clean-environment sync are documented or recorded as
      open questions; scanning is documented only if configured
