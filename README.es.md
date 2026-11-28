# ⚡ Contador de luz: plugin para Fenn

Lo que gasta tu PC ahora mismo, en vatios y en euros, con el precio PVPC de cada hora (España).

*[Read in English](README.md)*

La interfaz está en español e inglés: sigue el idioma de Windows y se cambia con los botones
**English / Español** al pie de la página del plugin.

Plugin para la notch de [Fenn](https://fenn.click) (Windows). Id del plugin: `vd-luz`.

## Qué hace

El plugin calcula cada 5 segundos cuántos vatios gasta tu ordenador y lo cruza con el
**precio PVPC de esa hora** que publica Red Eléctrica de España. Así ves:

- **Ahora**: vatios totales y lo que cuesta cada hora a este ritmo.
- **Precio**: céntimos por kWh y si la luz está **barata, media o cara** comparada con el resto del día.
- **Hoy** y **este mes**: kWh y euros acumulados.
- Una gráfica de barras con las 24 horas de hoy (y de mañana cuando REE las publica, hacia las 20:15).
- Un consejo: «ahora está cara, baja a las 03:00» o «buen momento para renders y descargas».

En la notch, el tile muestra lo que llevas gastado hoy y el rayo cambia de color según el precio.

## Detalles

- **GPU**: consumo real leído con `nvidia-smi` (si no hay NVIDIA, se estima en 25 W).
- **CPU**: `consumo en reposo + carga × (potencia máxima − reposo)`.
- **Resto del PC**: placa, RAM, discos y ventiladores (valor fijo).
- Se divide por la **eficiencia de la fuente** y se suman los **monitores** (se pueden excluir desde la página).

Todo es ajustable en `config.json`, que abres con el botón ⚙ de la página:

| Clave | Por defecto | Qué es |
|---|---|---|
| `cpu_ppt_w` | 76 | Potencia de la CPU a plena carga (W) |
| `cpu_idle_w` | 12 | Potencia de la CPU en reposo (W) |
| `resto_pc_w` | 40 | Placa, RAM, discos, ventiladores (W) |
| `eficiencia_fuente` | 0.87 | Eficiencia de la fuente (0–1) |
| `monitores_w` | 45 | Todos los monitores juntos (W) |
| `incluir_monitores` | true | Sumar los monitores |
| `precio_reserva` | 0.15 | €/kWh si no hay conexión |

> Es una **estimación**. Para una cifra exacta necesitarías un enchufe medidor. El PVPC solo aplica si tienes
> la tarifa regulada; con mercado libre, el precio por horas te sirve para saber cuándo es barato producir.

## Requisitos

- Windows 10 u 11 con [Fenn](https://fenn.click) 0.6 o posterior.
- [Python 3.8+](https://www.python.org/downloads/windows/) disponible como `python` en el PATH.
- `psutil` (para la carga de la CPU). Sin él, la CPU se estima con un valor fijo.
- Opcional: tarjeta NVIDIA con `nvidia-smi` para medir el consumo real de la GPU.

## Instalación

**Desde Fenn (recomendado)**

1. En Fenn, abre la sección de **Plugins** y elige instalar desde un enlace de GitHub.
2. Pega la dirección de este repositorio: `https://github.com/adrielmajo/fenn-contador-luz`.
3. Acepta el aviso: los plugins se ejecutan con tus permisos, como cualquier programa.
4. Instala la dependencia: `python -m pip install psutil`

**A mano**

1. Descarga el ZIP de la última versión (**Releases**) o pulsa **Code → Download ZIP**.
2. Copia la carpeta en `%APPDATA%\Fenn\plugins\vd-luz` (el nombre de la carpeta tiene que ser `vd-luz`).
3. Fenn la detecta sola en unos segundos. Si no, reinícialo.
4. Instala la dependencia: `python -m pip install psutil`

Para desinstalar, borra `%APPDATA%\Fenn\plugins\vd-luz` y sus datos en `%APPDATA%\Fenn\plugin-data\vd-luz`.

## Archivos

| Archivo | Para qué |
|---|---|
| `LICENSE` | GNU GPL v3.0 |
| `README.es.md` | Este documento |
| `README.md` | Este documento en inglés |
| `THIRD-PARTY-NOTICES.txt` | Licencia MIT del SDK `fenn.py` |
| `fenn.py` | SDK de plugins de Fenn para Python (MIT) |
| `i18n.py` | Textos de la interfaz en inglés y español |
| `main.py` | El plugin (lógica y vistas de la notch) |
| `plugin.toml` | Manifiesto que lee Fenn (nombre, icono, comando, tamaño) |
| `requirements.txt` | Dependencias de Python |
| `win.py` | Utilidades de Windows con ctypes (ventanas, inactividad, portapapeles, papelera) |

## Privacidad

Solo se conecta a `apidatos.ree.es` para descargar los precios públicos. No envía ningún dato tuyo.

## Licencia

Código bajo **GNU GPL v3.0** (ver [LICENSE](LICENSE)). El archivo `fenn.py` es el SDK de plugins de Fenn,
distribuido bajo licencia MIT (ver [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt)).

Plugin no oficial: no está afiliado a Fenn ni a sus autores.
