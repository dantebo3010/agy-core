# Minimal AGY Core Plugin Example

This 30-line example shows how to extend `agy-gatekeeper` with your own CLI subcommands **without modifying `agy-core` source code**, using standard PEP 621 `entry_points`.

## Try It Locally

```bash
cd examples/minimal_plugin
pip install -e .
agy-gatekeeper hello --name Community
```

Expected output:

```text
👋 Hello, Community! Loaded via agy_core.plugins entry_points.
```

## Uninstall

```bash
pip uninstall agy-plugin-hello
```
