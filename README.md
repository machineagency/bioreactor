# Machine Agency Bioreactor

This repository hosts files to build and operate Machine Agency Bioreactor, a modular toolkit for developing custom bioreactors.
Our toolkit contains custom hardware and software for adding chemicals, monitoring the mixture, and refining outputs.
The current toolkit is designed to support various biological applications, automated processes which involve several biochemical reactions that are comparable to other synthetic biology processes.

## How it works

The bioreactor is built from **modules**: exchangeable functional units (pumps, LEDs, sensors, camera) that each run on their own [Seeed XIAO ESP32S3](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) microcontroller.

- **Firmware** (CircuitPython) runs on each XIAO. Each module has a `MODULE_ID` set in `firmware/boot.py`, so the host identifies it independent of USB plug order.
- **Host** (Python) talks to every module over USB serial using JSON-RPC 2.0 at 115200 baud. On connect, the host asks each module for its capabilities and generates Python methods for the commands it supports.
- **Notebooks** (Jupyter) are the main interface for running and documenting experiments.

```python
from host import Bioreactor

bio = Bioreactor("My_Experiment")
bio.scan()                 # discover all connected modules
bio.list_modules()
mod = bio.get(3)           # module with MODULE_ID = 3
mod.blink(duration=1)
mod.read_sensor(sensor="as7341")
```

## Repository structure

| Path | Contents |
| --- | --- |
| `host/` | Python package: `Bioreactor` (system manager) and `Module` (one physical XIAO) |
| `firmware/` | CircuitPython firmware: `boot.py` (hardware registry), `code.py` (JSON-RPC loop), `drivers/`, bundled `lib/` |
| `notebooks/` | Getting started, motor calibration, camera test |
| `configs/` | Module calibration files (e.g., peristaltic pump flow rates) |
| `bioreactor_pcb_v0/`, `bioreactor_parallel_pcb_v1/` | KiCad PCB designs |

## Getting started

### 1. Flash the firmware

1. Install CircuitPython (tested with v10.0.3) on the XIAO ESP32S3 using the web [CircuitPython installer](https://circuitpython.org/board/seeed_xiao_esp32s3/). Your browser must support Web Serial (e.g., Chrome).
2. Copy the contents of `firmware/` onto the `CIRCUITPY` drive.
3. In `boot.py`, set a unique `MODULE_ID` and `MODULE_NAME` for each module, and list the drivers it uses in `DRIVERS`.

### 2. Run the host

```bash
pip install pyserial jupyter
jupyter notebook notebooks/01_basic_connection.ipynb
```

### Supported hardware

- AS7341 11-channel spectral sensor
- SCD4x CO₂ / temperature / humidity sensor
- DC motors (peristaltic pumps)
- LEDs
- OV2640 camera (XIAO ESP32S3 Sense only)

## Citation

If you use this project, please cite it using the metadata in [`CITATION.cff`](CITATION.cff) (GitHub's "Cite this repository" button).

## License

This project is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE).

Third-party CircuitPython libraries bundled in `firmware/lib/` (Adafruit) remain under their original MIT licenses.
