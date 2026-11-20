"""Tests of `medir_subhojas` and of the inventory pages one nested sheet yields.

`TPVModuleForm` has tabs whose own `TPageControl` holds more sheets
(«Parámetros secundarios», «Degradación», «IAM personalizado»). `que:formulario`
reads only the sheet on screen, so `inventariar` presses each nested sheet by name
and records one page per sheet; a tab without them keeps its one page.
"""

from medir_cliente import Json
from medir_inventario import inventariar
from medir_subhojas import subhojas_por_pestana

# pytest finds the autouse fixture through this import; the tests never call it.
from pvsyst_falso import PVsystFalso, control, formulario
from pvsyst_falso import sin_esperas  # noqa: F401

FORM = "TPVModuleForm"
PRINCIPAL = "Parámetros del modelo"
COMERCIAL = "Comercial"
SUBHOJAS = ["Parámetros secundarios", "Degradación", "IAM personalizado"]


def controles_de_la_ventana() -> list[Json]:
    """The flat list `que:inventario` answers for the window, as Win32 reports it.

    `0x100` is the page control of the window, `0x110` the one inside the tab
    «Parámetros del modelo» and `0x111` and on the sheets it holds. The page control
    `0x120` inside «Parámetros secundarios» is the third level, which is not read.
    """
    return [
        control("TPageControl", "0x100", "0x1"),
        control("TTabSheet", "0x101", "0x100", PRINCIPAL),
        control("TPageControl", "0x110", "0x101"),
        control("TTabSheet", "0x111", "0x110", SUBHOJAS[0]),
        control("TPageControl", "0x120", "0x111"),
        control("TTabSheet", "0x121", "0x120", "Modelo"),
        control("TTabSheet", "0x122", "0x120", "I/V medido"),
        control("TTabSheet", "0x112", "0x110", SUBHOJAS[1]),
        control("TTabSheet", "0x113", "0x110", SUBHOJAS[2]),
        control("TTabSheet", "0x102", "0x100", COMERCIAL),
        control("TTabSheet", "0x103", "0x100", "Gráficos"),
    ]


def modulo() -> PVsystFalso:
    """A window with two tabs, the first one holding three nested sheets.

    Pages 0 and 1 are the two tabs; pages 2 to 4 are the nested sheets, in the
    order `que:inventario` lists them.
    """
    f = formulario(
        ["modelo"],
        ["precio"],
        ["cfv"],
        ["anual"],
        ["iam"],
        pestanas=[PRINCIPAL, COMERCIAL],
    )
    c = PVsystFalso({FORM: f}, {})
    c.inventarios = {FORM: {"controles": controles_de_la_ventana()}}
    c.subhojas = dict(zip(SUBHOJAS, (2, 3, 4)))
    return c


def test_a_tab_with_nested_sheets_yields_one_page_per_sheet() -> None:
    c = modulo()

    r = inventariar(c, FORM)

    assert [
        (p["indice"], p["pestana"], p.get("subpestana")) for p in r["pestanas"]
    ] == [
        (0, PRINCIPAL, SUBHOJAS[0]),
        (0, PRINCIPAL, SUBHOJAS[1]),
        (0, PRINCIPAL, SUBHOJAS[2]),
        (1, COMERCIAL, None),
    ]
    # The sheet shown by default is pressed like the others: its own page is read,
    # not the one the tab happened to show when it was selected.
    assert [p["campos"][0]["etiqueta"] for p in r["pestanas"]] == [
        "cfv",
        "anual",
        "iam",
        "precio",
    ]
    assert c.clics == SUBHOJAS
    assert r["errores"] == [] and c.pagina[FORM] == 0


def test_a_tab_without_nested_sheets_keeps_its_page_as_it_was() -> None:
    c = modulo()

    paginas = inventariar(c, FORM)["pestanas"]
    (comercial,) = [p for p in paginas if p["pestana"] == COMERCIAL]

    assert list(comercial) == ["indice", "pestana", "campos", "botones", "rotulos"]
    assert [x["etiqueta"] for x in comercial["campos"]] == ["precio"]


def test_a_nested_sheet_that_does_not_open_is_an_error_and_no_page() -> None:
    c = modulo()
    c.botones = {SUBHOJAS[2]: {"error": "the caption is not on screen"}}

    r = inventariar(c, FORM)

    assert [p.get("subpestana") for p in r["pestanas"]] == [
        SUBHOJAS[0],
        SUBHOJAS[1],
        None,
    ]
    (error,) = [e for e in r["errores"] if "subpestana" in e]
    assert error["indice"] == 0 and error["pestana"] == PRINCIPAL
    assert error["subpestana"] == SUBHOJAS[2]
    assert "not on screen" in error["texto"]


def test_only_one_level_of_nested_sheets_is_read() -> None:
    controles = [
        control("TPageControl", "0x100", "0x1"),
        control("TTabSheet", "0x101", "0x100", "Curva I/V medida"),
        control("TPageControl", "0x110", "0x101"),
        control("TTabSheet", "0x111", "0x110", "Modelo"),
        control("TTabSheet", "0x112", "0x110", "I/V medido"),
    ]

    assert subhojas_por_pestana(controles) == {
        "Curva I/V medida": ["Modelo", "I/V medido"]
    }


def test_the_sheets_of_a_tab_are_the_ones_of_its_own_page_control() -> None:
    assert subhojas_por_pestana(controles_de_la_ventana()) == {PRINCIPAL: SUBHOJAS}
