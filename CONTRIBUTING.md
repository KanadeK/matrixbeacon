# Contributing

Keep the matrix engine deterministic and offline. New rules need a stable rule
ID, a positive fixture, a negative fixture, and an explanation of whether the
rule is based on static evidence or an unsupported runtime assumption.

Run the full local gate before opening a pull request:

```console
python scripts/check.py
```

Do not include real repository secrets, private workflow contents, or generated
build directories in an issue or pull request.
