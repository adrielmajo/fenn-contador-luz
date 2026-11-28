# ⚡ Power Cost Meter: a Fenn plugin

What your PC is drawing right now, in watts and in euros, with Spain's hourly PVPC electricity price.

*[Leer en español](README.es.md)*

Plugin for the [Fenn](https://fenn.click) notch (Windows). Plugin id: `vd-luz`.

## What it does

Every 5 seconds the plugin works out how many watts your computer is using and combines it with
the **PVPC price for that hour** published by Red Eléctrica de España. You see:

- **Now**: total watts and what an hour at this rate costs.
- **Price**: cents per kWh and whether power is **cheap, average or pricey** compared with the rest of the day.
- **Today** and **this month**: kWh and euros so far.
- A bar chart of today's 24 hours (and tomorrow's once REE publishes them, around 20:15).
- A tip: "power is pricey right now, it drops at 03:00" or "a good time for renders and downloads".

In the notch, the tile shows what you've spent today and the bolt changes colour with the price.

## Details

- **GPU**: real power read with `nvidia-smi` (without NVIDIA it's estimated at 25 W).
- **CPU**: `idle power + load × (max power − idle)`.
- **Rest of the PC**: motherboard, RAM, drives and fans (fixed value).
- Divided by the **PSU efficiency**, plus the **monitors** (they can be excluded from the page).

Everything is adjustable in `config.json`, which you open with the ⚙ button on the page:

| Key | Default | What it is |
|---|---|---|
| `cpu_ppt_w` | 76 | CPU power at full load (W) |
| `cpu_idle_w` | 12 | CPU power at idle (W) |
| `resto_pc_w` | 40 | Motherboard, RAM, drives, fans (W) |
| `eficiencia_fuente` | 0.87 | PSU efficiency (0–1) |
| `monitores_w` | 45 | All monitors together (W) |
| `incluir_monitores` | true | Add the monitors |
| `precio_reserva` | 0.15 | €/kWh when offline |

> It's an **estimate**. For an exact figure you'd need a plug-in power meter. The PVPC only applies if you're
> on Spain's regulated tariff; on other tariffs, the hourly price still tells you when power is cheap to produce.

## Language

The interface is in **English** and **Spanish**. It follows your Windows display language
(Spanish if Windows is in Spanish, English otherwise), and you can switch it any time with the
**English / Español** chips at the bottom of the plugin's page.

## Requirements

- Windows 10 or 11 with [Fenn](https://fenn.click) 0.6 or later.
- [Python 3.8+](https://www.python.org/downloads/windows/) available as `python` on the PATH.
- `psutil` (for CPU load). Without it, the CPU is estimated with a fixed value.
- Optional: an NVIDIA card with `nvidia-smi` to read the GPU's real power draw.

## Install

**From Fenn (recommended)**

1. In Fenn, open **Plugins** and choose to install from a GitHub link.
2. Paste this repository's address: `https://github.com/adrielmajo/fenn-contador-luz`.
3. Accept the notice: plugins run with your permissions, like any program.
4. Install the dependency: `python -m pip install psutil`

**By hand**

1. Download the ZIP of the latest version (**Releases**) or click **Code → Download ZIP**.
2. Copy the folder to `%APPDATA%\Fenn\plugins\vd-luz` (the folder must be named `vd-luz`).
3. Fenn picks it up within a few seconds. If not, restart Fenn.
4. Install the dependency: `python -m pip install psutil`

To uninstall, delete `%APPDATA%\Fenn\plugins\vd-luz` and its data in `%APPDATA%\Fenn\plugin-data\vd-luz`.

## Files

| File | What for |
|---|---|
| `LICENSE` | GNU GPL v3.0 |
| `README.es.md` | This document in Spanish |
| `README.md` | This document |
| `THIRD-PARTY-NOTICES.txt` | MIT license of the `fenn.py` SDK |
| `fenn.py` | Fenn's Python plugin SDK (MIT) |
| `i18n.py` | English / Spanish interface texts |
| `main.py` | The plugin (logic and notch views) |
| `plugin.toml` | Manifest Fenn reads (name, icon, command, size) |
| `requirements.txt` | Python dependencies |
| `win.py` | Windows helpers with ctypes (windows, idle time, clipboard, Recycle Bin) |

## Privacy

It only connects to `apidatos.ree.es` to download the public prices. It sends no data about you.

## License

Code under **GNU GPL v3.0** (see [LICENSE](LICENSE)). `fenn.py` is Fenn's plugin SDK,
distributed under the MIT license (see [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt)).

Unofficial plugin: not affiliated with Fenn or its authors.
