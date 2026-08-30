# MatrixBeacon implementation plan

## Dependency graph

```text
YAML loader → workflow model → matrix expansion → findings/policy
                                      ├→ terminal/JSON/SARIF
                                      └→ self-contained HTML
fixtures → unit/CLI tests → release gate → wheel/sdist → GitHub Action
```

## Phases

1. Define the result model and the YAML boundary.
2. Implement static Cartesian expansion plus ordered include/exclude behavior.
3. Add diagnostics, policy exit codes, and deterministic renderers.
4. Add fixtures, CLI acceptance tests, action metadata, and the release gate.
5. Verify from a clean package install, then publish the repository and tag.

## Risks and mitigations

- GitHub expression semantics are broader than a small offline tool can safely
  reproduce. Dynamic expressions remain unknown and are never substituted.
- YAML 1.1 loaders can turn the workflow key `on` into a boolean. The loader
  uses scalar-preserving parsing so workflow keys remain literal strings.
- HTML reports must not create an injection surface from workflow text. All
  report content is escaped before insertion.

## Checkpoints

- After the engine: healthy and risky examples produce expected counts.
- After renderers: JSON/HTML/SARIF agree on findings and exit status.
- Before release: full `python scripts/check.py` and isolated wheel install pass.
