"""Contador de luz: what the PC costs right now with Spain's hourly PVPC price.

Power is estimated every 5 s: the GPU's real draw from nvidia-smi, the CPU's
from its load and package power, plus the rest of the PC, the PSU loss and the
monitors (all adjustable in config.json in the data folder). Prices come from
Red Eléctrica's public API (apidatos.ree.es), no key needed.
"""
import datetime as dt
import json
import subprocess
import threading
import time
import urllib.request

import sys

import fenn

for _s in (sys.stdin, sys.stdout, sys.stderr):  # Fenn speaks UTF-8 JSON
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None

import i18n

app = fenn.Plugin()
NO_WINDOW = 0x08000000
EN = {
    "barata": "cheap", "media": "average", "cara": "pricey",
    "mañana ": "tomorrow ", "{pre}a las {h}": "{pre}at {h}",
    "Sin precios todavía.": "No prices yet.",
    "Hoy {eur}": "Today {eur}",
    "{w} W · luz {lv}": "{w} W · power {lv}",
    "Ahora la luz está cara. Baja {when} ({c} cént/kWh).": "Power is pricey right now. It drops {when} ({c} c/kWh).",
    "Ahora la luz está barata: buen momento para renders, descargas o actualizaciones.":
        "Power is cheap right now: a good time for renders, downloads or updates.",
    "Precio medio. La próxima hora barata es {when}.": "Average price. The next cheap hour is {when}.",
    "Precio medio.": "Average price.",
    " La más barata: {when} ({c} cént).": " Cheapest: {when} ({c} c).",
    "real": "real", "estimada": "estimated",
    "AHORA": "NOW", "{eur}/hora": "{eur}/hour",
    "PRECIO": "PRICE", "{c} cént": "{c} c",
    "kWh · luz {lv}": "kWh · {lv}", "kWh · sin conexión": "kWh · offline",
    "HOY": "TODAY", "ESTE MES": "THIS MONTH",
    "Precio PVPC por horas": "Hourly PVPC price",
    "Hoy": "Today", "Mañana": "Tomorrow",
    "CPU {c} W · GPU {g} W ({src}) · fuente {e} %": "CPU {c} W · GPU {g} W ({src}) · PSU {e} %",
    "Monitores ({w} W)": "Monitors ({w} W)",
    "Estimación. Ajusta los vatios en config.json (botón de engranaje). Precios: Red Eléctrica (PVPC).":
        "Estimate. Adjust the watts in config.json (gear button). Prices: Red Eléctrica (PVPC, Spain).",
    "Actualizar precios": "Refresh prices",
    "Abrir config.json": "Open config.json",
}
T = i18n.Lang(app, EN)

DEFAULTS = {
    "cpu_ppt_w": 76,        # Ryzen 5 5600X package power at full load
    "cpu_idle_w": 12,
    "resto_pc_w": 40,       # motherboard, RAM, SSD, fans
    "eficiencia_fuente": 0.87,
    "monitores_w": 45,      # both monitors together
    "incluir_monitores": True,
    "precio_reserva": 0.15,  # €/kWh when the API can't be reached
}
cfg = {**DEFAULTS, **(app.load("config", {}) or {})}
app.save("config", cfg)

hist = app.load("historial", {})        # {"2026-11-27": {"kwh": .., "eur": ..}}
prices = app.load("precios", {})        # {"2026-11-27T14": 0.1834}  €/kWh
lock = threading.Lock()
now_w = {"total": 0.0, "cpu": 0.0, "gpu": 0.0, "gpu_real": False}
last_fetch = {"day": "", "tomorrow": "", "at": 0.0, "error": ""}


def eur(x, d=2):
    if T.is_en:
        return f"€{x:,.{d}f}"
    return f"{x:,.{d}f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def num(x, d=2):
    return f"{x:.{d}f}" if T.is_en else f"{x:.{d}f}".replace(".", ",")


# ------------------------------------------------------------------ prices
def fetch_day(day):
    url = ("https://apidatos.ree.es/es/datos/mercados/precios-mercados-tiempo-real"
           f"?start_date={day}T00:00&end_date={day}T23:59&time_trunc=hour")
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                               "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read())
    got = {}
    for inc in data.get("included", []):
        if inc.get("type") == "PVPC" or inc.get("attributes", {}).get("title") == "PVPC":
            for v in inc["attributes"]["values"]:
                got[v["datetime"][:13]] = round(v["value"] / 1000, 5)
    return got


def refresh_prices(force=False):
    today = dt.date.today()
    t = today.isoformat()
    tm = (today + dt.timedelta(days=1)).isoformat()
    try:
        if force or last_fetch["day"] != t or sum(k.startswith(t) for k in prices) < 23:
            got = fetch_day(t)
            if got:
                prices.update(got)
                last_fetch["day"] = t
        # Tomorrow's prices are published around 20:15.
        if dt.datetime.now().hour >= 20 and last_fetch["tomorrow"] != tm:
            got = fetch_day(tm)
            if len(got) >= 23:
                prices.update(got)
                last_fetch["tomorrow"] = tm
        last_fetch["error"] = ""
    except Exception as e:
        last_fetch["error"] = str(e)[:80]
    keep = (today - dt.timedelta(days=2)).isoformat()
    for k in [k for k in prices if k < keep]:
        prices.pop(k)
    app.save("precios", prices)
    last_fetch["at"] = time.time()


def price_at(when):
    return prices.get(when.strftime("%Y-%m-%dT%H"))


def price_now():
    p = price_at(dt.datetime.now())
    return (p, True) if p is not None else (cfg["precio_reserva"], False)


def day_prices(day):
    return [prices.get(f"{day.isoformat()}T{h:02d}") for h in range(24)]


def level(p, day):
    vals = sorted(v for v in day_prices(day) if v is not None)
    if p is None or len(vals) < 6:
        return "media"
    if p <= vals[len(vals) // 3]:
        return "barata"
    if p >= vals[(2 * len(vals)) // 3]:
        return "cara"
    return "media"


LEVEL_COLOR = {"barata": "green", "media": "yellow", "cara": "red"}
LEVEL_HEX = {"barata": "#3DDC84", "media": "#FFD23F", "cara": "#FF3B6B"}


# ------------------------------------------------------------------ power
def gpu_watts():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=power.draw", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=4,
                             creationflags=NO_WINDOW).stdout
        return sum(float(x) for x in out.split() if x.replace(".", "", 1).isdigit()), True
    except Exception:
        return 25.0, False


def sampler():
    if psutil:
        psutil.cpu_percent(None)
    last = time.time()
    tick = 0
    while True:
        time.sleep(5)
        try:
            cpu = (psutil.cpu_percent(None) / 100) if psutil else 0.2
            gw, real = gpu_watts()
            cw = cfg["cpu_idle_w"] + cpu * (cfg["cpu_ppt_w"] - cfg["cpu_idle_w"])
            pc = (cw + gw + cfg["resto_pc_w"]) / max(0.5, cfg["eficiencia_fuente"])
            total = pc + (cfg["monitores_w"] if cfg["incluir_monitores"] else 0)
            t = time.time()
            dt_h = min(t - last, 60) / 3600
            last = t
            p, _ = price_now()
            kwh = total * dt_h / 1000
            day = dt.date.today().isoformat()
            with lock:
                now_w.update(total=total, cpu=cw, gpu=gw, gpu_real=real)
                d = hist.setdefault(day, {"kwh": 0.0, "eur": 0.0})
                d["kwh"] += kwh
                d["eur"] += kwh * p
            tick += 1
            if tick % 12 == 0:      # every minute
                app.save("historial", hist)
            if time.time() - last_fetch["at"] > 3600 or (
                    dt.datetime.now().hour >= 20 and last_fetch["tomorrow"] !=
                    (dt.date.today() + dt.timedelta(days=1)).isoformat() and
                    time.time() - last_fetch["at"] > 900):
                refresh_prices()
        except Exception as e:
            app.log(f"sampler: {e}", "error")


# ------------------------------------------------------------------ views
def month_total():
    pre = dt.date.today().strftime("%Y-%m")
    with lock:
        return sum(v["eur"] for k, v in hist.items() if k.startswith(pre)), \
            sum(v["kwh"] for k, v in hist.items() if k.startswith(pre))


def best_hours():
    """Next cheap hour from now and the cheapest hour left (today + tomorrow)."""
    now = dt.datetime.now().replace(minute=0, second=0, microsecond=0)
    ahead = []
    for i in range(1, 30):
        h = now + dt.timedelta(hours=i)
        p = price_at(h)
        if p is not None:
            ahead.append((h, p))
    nxt = next(((h, p) for h, p in ahead if level(p, h.date()) == "barata"), None)
    cheapest = min(ahead, key=lambda x: x[1]) if ahead else None
    return nxt, cheapest


def when_txt(h):
    today = dt.date.today()
    pre = "" if h.date() == today else T("mañana ")
    return T("{pre}a las {h}", pre=pre, h=f"{h.hour:02d}:00")


def bars(day, width=520, height=86):
    vals = day_prices(day)
    known = [v for v in vals if v is not None]
    if not known:
        return fenn.text(T("Sin precios todavía."), color="faint")
    top = max(known) * 1.08
    bw = width / 24
    shapes = []
    hour = dt.datetime.now().hour if day == dt.date.today() else -1
    for i, v in enumerate(vals):
        if v is None:
            continue
        hgt = max(3, (v / top) * (height - 18))
        col = LEVEL_HEX[level(v, day)]
        if i != hour:
            col += "99"
        shapes.append(fenn.rect(i * bw + 1.5, height - 14 - hgt, bw - 3, hgt, fill=col, radius=3))
        if i % 3 == 0:
            shapes.append(fenn.label(i * bw + bw / 2, height - 12, f"{i}", size=10,
                                     color="#FFFFFF80", anchor="center"))
    if hour >= 0:
        shapes.append(fenn.rect(hour * bw, 0, bw, height - 14, stroke="#FFFFFF", width=1, radius=3))
    return fenn.canvas(height, shapes, width=width)


view_day = 0  # 0 today, 1 tomorrow


def draw():
    with lock:
        w = now_w["total"]
        today_d = hist.get(dt.date.today().isoformat(), {"kwh": 0.0, "eur": 0.0})
        hoy_eur, hoy_kwh = today_d["eur"], today_d["kwh"]
        cw, gw, real = now_w["cpu"], now_w["gpu"], now_w["gpu_real"]
    p, live = price_now()
    lv = level(p, dt.date.today()) if live else "media"
    per_h = w / 1000 * p
    mes_eur, mes_kwh = month_total()

    app.tile(fenn.row([
        fenn.icon("lightning", size=26, color=LEVEL_COLOR[lv], fill=True),
        fenn.column([
            fenn.text(T("Hoy {eur}", eur=eur(hoy_eur)), bold=True),
            fenn.text(T("{w} W · luz {lv}", w=f"{w:.0f}", lv=T(lv)), size="small", color="dim"),
        ], gap=0),
    ], gap=8, align="center"))

    nxt, cheapest = best_hours()
    if lv == "cara" and nxt:
        tip = T("Ahora la luz está cara. Baja {when} ({c} cént/kWh).", when=when_txt(nxt[0]), c=num(nxt[1] * 100, 1))
    elif lv == "barata":
        tip = T("Ahora la luz está barata: buen momento para renders, descargas o actualizaciones.")
    elif nxt:
        tip = T("Precio medio. La próxima hora barata es {when}.", when=when_txt(nxt[0]))
    else:
        tip = T("Precio medio.")
    if cheapest:
        tip += T(" La más barata: {when} ({c} cént).", when=when_txt(cheapest[0]), c=num(cheapest[1] * 100, 1))

    day = dt.date.today() + dt.timedelta(days=view_day)
    has_tm = any(v is not None for v in day_prices(dt.date.today() + dt.timedelta(days=1)))

    def stat(title, big, sub, color=None):
        return fenn.card([
            fenn.text(title, size="small", color="dim"),
            fenn.text(big, size="title", bold=True, color=color),
            fenn.text(sub, size="small", color="faint"),
        ], padding=10, gap=2)

    gpu_src = T("real") if real else T("estimada")
    app.page(fenn.column([
        fenn.grid(4, [
            stat(T("AHORA"), f"{w:.0f} W", T("{eur}/hora", eur=eur(per_h, 3))),
            stat(T("PRECIO"), T("{c} cént", c=num(p * 100, 1)),
                 T("kWh · luz {lv}", lv=T(lv)) if live else T("kWh · sin conexión"), LEVEL_COLOR[lv]),
            stat(T("HOY"), eur(hoy_eur), f"{num(hoy_kwh, 2)} kWh"),
            stat(T("ESTE MES"), eur(mes_eur), f"{num(mes_kwh, 1)} kWh"),
        ], gap=8),
        fenn.text(tip, size="small", wrap=True, color=LEVEL_COLOR[lv] if lv != "media" else "text"),
        fenn.row([
            fenn.text(T("Precio PVPC por horas"), size="small", color="dim", bold=True),
            fenn.spacer(),
            fenn.chips("dia", [T("Hoy"), T("Mañana")] if has_tm else [T("Hoy")], min(view_day, 1 if has_tm else 0)),
        ], align="center"),
        bars(day),
        fenn.divider(),
        fenn.row([
            fenn.text(T("CPU {c} W · GPU {g} W ({src}) · fuente {e} %", c=f"{cw:.0f}", g=f"{gw:.0f}", src=gpu_src,
                        e=int(cfg['eficiencia_fuente'] * 100)),
                      size="small", color="faint"),
            fenn.spacer(),
            fenn.toggle("monitores", cfg["incluir_monitores"], label=T("Monitores ({w} W)", w=cfg['monitores_w'])),
        ], align="center"),
        fenn.row([
            fenn.text(T("Estimación. Ajusta los vatios en config.json (botón de engranaje). Precios: Red Eléctrica (PVPC).")
                      + (f"  ⚠ {last_fetch['error']}" if last_fetch["error"] else ""),
                      size="small", color="faint", wrap=True),
            fenn.spacer(),
            T.chips(),
        ], align="center"),
    ], gap=10, scroll=True), actions=[
        {"id": "refrescar", "icon": "arrow-clockwise", "tooltip": T("Actualizar precios")},
        {"id": "config", "icon": "gear", "tooltip": T("Abrir config.json")},
    ])


T.on_change(lambda: draw())


@app.on("dia")
def _(e):
    global view_day
    view_day = e["value"]["index"]
    draw()


@app.on("monitores")
def _(e):
    cfg["incluir_monitores"] = bool(e.get("value"))
    app.save("config", cfg)
    draw()


@app.on("refrescar")
def _(e):
    refresh_prices(force=True)
    draw()


@app.on("config")
def _(e):
    import os
    app.open(os.path.join(app.data_dir, "config.json"))


@app.on_message("page_open")
def _(m):
    draw()


@app.on_message("shutdown")
def _(m):
    app.save("historial", hist)


def reload_cfg():
    fresh = app.load("config", None)
    if isinstance(fresh, dict):
        cfg.update(fresh)


app.every(5, lambda: (draw() if app.page_open else None))
app.every(30, lambda: (reload_cfg(), draw()))

threading.Thread(target=refresh_prices, daemon=True).start()
threading.Thread(target=sampler, daemon=True).start()
draw()
app.run()
