# Research and differentiation

Research date: 2026-08-30.

## Problem signal

GitHub documents a matrix as a Cartesian product of dimension values, with
`include` adding or augmenting combinations and `exclude` removing matching
combinations. That behavior is easy to read in YAML but hard to review when a
workflow has several dimensions, exceptions, and a runtime-generated matrix.
The official documentation is the semantic reference for this project:

- <https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/run-job-variations>

## Representative adjacent projects

| Project | What it does | Why MatrixBeacon is different |
| --- | --- | --- |
| `rhysd/actionlint` | Broad static workflow syntax and expression linting | MatrixBeacon is a focused expansion and rule-impact report; it does not replace actionlint. |
| `instantcocoa/ions` | Runs GitHub Actions locally, including matrix jobs | MatrixBeacon never executes jobs or containers; it audits the plan before a run. |
| `timoa/workflow-editor` | Visual editing of workflow YAML | MatrixBeacon is a deterministic CLI/Action for CI review, not an editor. |
| GitHub Actions visualization graph | Shows a completed workflow run | MatrixBeacon works before execution and includes unmatched `include`/`exclude` evidence. |

The search also surfaced many broad AI-slide, evidence, agent-governance, and
release-audit tools. Those are outside this project's problem boundary and are
not reused. The local and authenticated `KanadeK` repository inventory was
checked before choosing the name; `matrixbeacon` was not present.

## Non-goals

- No live GitHub API calls.
- No expression evaluator for `needs`, event payloads, or secrets.
- No workflow execution or container orchestration.
- No claim that static expansion proves runtime job success.
