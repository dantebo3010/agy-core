## Summary
Briefly describe the change and the problem it solves.

## Checklist
- [ ] Zero third-party runtime dependencies preserved (`pyproject.toml` `dependencies = []`).
- [ ] Cross-platform safe (Windows + POSIX paths/locks).
- [ ] No hardcoded personal paths, tokens, or private vertical logic.
- [ ] Added or updated automated tests (`pytest -m "not slow and not real_bus" -q`).
- [ ] Passed static anti-hypocrisy audit (`python -m agy_builder.gatekeeper audit-code --path agy_builder`).
- [ ] Updated `CHANGELOG.md` / `README.md` if user-facing behavior changed.
