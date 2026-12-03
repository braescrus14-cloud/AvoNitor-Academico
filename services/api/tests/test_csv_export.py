import csv
import io

from avonitor_api.csv_export import cell, csv_text


def test_text_that_a_spreadsheet_would_run_as_a_formula_goes_as_text():
    # Un nombre de nodo como =HYPERLINK(...) se ejecutaba al abrir el reporte en una hoja.
    for name in ('=HYPERLINK("http://x")', "+1+1", "-2+3", "@SUM(A1)", "\tx", "\rx"):
        assert cell(name) == f"'{name}"
    assert cell("Nodo 1") == "Nodo 1"


def test_numbers_keep_their_sign_and_empty_stays_empty():
    assert (cell(-2.5), cell(-3), cell(None), cell(True), cell(False)) == (
        "-2.5",
        "-3",
        "",
        "1",
        "0",
    )


def test_the_escaped_cell_survives_the_csv_quoting():
    text = csv_text(["node_name", "avg"], [['=1+1, "x"', -1.5]])
    [row] = list(csv.DictReader(io.StringIO(text)))
    assert row == {"node_name": '\'=1+1, "x"', "avg": "-1.5"}
