# Bioreactor Project

## Project Architecture

This is a bioreactor control system for running biology experiments with modular hardware units.

**Hardware**: Seeed XIAO ESP32S3 microcontrollers connected over USB serial, each running CircuitPython firmware.

**Communication**: JSON-RPC 2.0 over serial (115200 baud). Every command is a JSON request; every response is a JSON result or error.

**Key abstractions**:
- `Bioreactor` (`host/bioreactor.py`) — system manager; scans USB ports, owns the `modules` dict
- `Module` (`host/module.py`) — represents one physical XIAO; auto-discovers capabilities from firmware via `get_capabilities`, then dynamically generates Python methods for each command
- Each module has a firmware-defined `MODULE_ID` (set in `boot.py`) so identity is independent of USB plug order
- Firmware lives in `firmware/`; notebooks in `notebooks/` use the `host` package directly

**Typical call chain**:
```
bio.scan() → Module.__init__() → _discover() → send_command('get_capabilities')
mod.blink(duration=1) → send_command('blink', {'duration': 1}) → JSON-RPC over serial
```

**Sensors currently in use**: AS7341 spectral sensor (`read_sensor(sensor='as7341')`), SCD4x CO₂/temp/humidity

## Workflow Rules

- Before any code rewrite or refactoring, **read all relevant files first** and summarize your understanding. Do NOT start editing until the plan is confirmed.
- When refactoring, be explicit about which abstraction layer each behavior belongs to (e.g., `Bioreactor` vs. `Module` vs. firmware).
- For multi-file changes, create a todo list before touching any file.

## Language & Tools

- **Python** (host-side), **CircuitPython** (firmware)
- Jupyter notebooks for interactive testing and documentation
- `pyserial` for USB serial communication
- No test suite yet — verify changes by running notebook cells manually
