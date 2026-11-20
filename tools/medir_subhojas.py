"""The nested sheets of each main tab, read from the flat control list of a window.

`gui_observar que:inventario` lists every control of the form with its class, its
window handle and the handle of its parent, the pages that are not shown included;
`que:formulario` reads only the tab on screen. `subhojas_por_pestana` finds in that
flat list the tabs that hold a page control of their own and the sheets that page
control holds, so `medir_inventario.inventariar` can press each of them by name.

Measured on 8.1.8: the main sheets of the window hang from the window's first page
control, and the sheets of a tab hang from the page control inside that sheet. Only
that second level is read here. A nested sheet that holds a page control of its own
(`TPVModuleForm` → «Curva I/V medida» → «Modelo», «I/V medido») stays one page of
its parent sheet: the third level is not measured.
"""

from __future__ import annotations

from collections.abc import Iterable

from medir_cliente import Json

PAGINA = "TTabSheet"
CONTROL_DE_PAGINAS = "TPageControl"


def _de_clase(clase: str, controles: list[Json]) -> list[Json]:
    return [c for c in controles if c.get("clase") == clase]


def _sin_repetir(textos: Iterable[object]) -> list[str]:
    """The names once, in the order the inventory lists them."""
    nombres: list[str] = []
    for texto in textos:
        if texto and texto not in nombres:
            nombres.append(str(texto))
    return nombres


def _control_principal(controles: list[Json]) -> str | None:
    """The window's own page control: the first one that no tab sheet holds."""
    hojas = {c.get("hwnd") for c in _de_clase(PAGINA, controles)}
    for control in _de_clase(CONTROL_DE_PAGINAS, controles):
        hwnd, padre = control.get("hwnd"), control.get("parent")
        if isinstance(hwnd, str) and padre not in hojas:
            return hwnd
    return None


def _anidado(hoja: Json, controles: list[Json]) -> str | None:
    """The page control this tab holds, which owns the sheets to measure."""
    for control in _de_clase(CONTROL_DE_PAGINAS, controles):
        hwnd = control.get("hwnd")
        if control.get("parent") == hoja.get("hwnd") and isinstance(hwnd, str):
            return hwnd
    return None


def subhojas_por_pestana(controles: list[Json]) -> dict[str, list[str]]:
    """Main tab caption -> the captions of its nested sheets, in strip order.

    A tab without a page control of its own is absent from the answer, and a sheet
    whose `texto` is blank is skipped: a name no reader can group by is not one.
    """
    principal = _control_principal(controles)
    if principal is None:
        return {}
    paginas = _de_clase(PAGINA, controles)
    encontradas: dict[str, list[str]] = {}
    for hoja in paginas:
        texto = hoja.get("texto")
        if hoja.get("parent") != principal or not isinstance(texto, str) or not texto:
            continue
        anidado = _anidado(hoja, controles)
        nombres = _sin_repetir(
            s.get("texto")
            for s in paginas
            if anidado is not None and s.get("parent") == anidado
        )
        if nombres:
            encontradas[texto] = nombres
    return encontradas
