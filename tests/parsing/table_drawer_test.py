from __future__ import annotations

from io import BytesIO

import pytest
from bs4 import BeautifulSoup
from PIL import Image


@pytest.mark.unit
@pytest.mark.parametrize(
    ("rows", "expected"),
    (
        pytest.param(
            "<tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr>",
            [["A", "B"], ["1", "2"]],
            id="column headers",
        ),
        pytest.param(
            "<tr><th></th><th>A</th><th>B</th></tr><tr><th>x</th><td>1</td><td>2</td></tr>",
            [["", "A", "B"], ["x", "1", "2"]],
            id="column and row headers",
        ),
        pytest.param(
            "<tr><td>1</td><td>2</td></tr><tr><th>x</th><td>3</td></tr>",
            [["1", "2"], ["x", "3"]],
            id="row header stays in its row",
        ),
        pytest.param(
            "<thead><tr><td>A</td><td>B</td></tr></thead><tbody><tr><td>1</td><td>2</td></tr></tbody>",
            [["A", "B"], ["1", "2"]],
            id="thead without th",
        ),
        pytest.param(
            "<tr><th>A</th><th>B</th><th>C</th></tr><tr><td>1</td></tr>",
            [["A", "B", "C"], ["1", "", ""]],
            id="short row",
        ),
        pytest.param(
            "<tr><td>1</td><td>2</td></tr><tr></tr><tr><td>3</td><td>4</td></tr>",
            [["1", "2"], ["3", "4"]],
            id="empty row",
        ),
        pytest.param(
            "<tr><td colspan='2'>A</td><td>B</td></tr><tr><td>1</td><td>2</td><td>3</td></tr>",
            [["A", "", "B"], ["1", "2", "3"]],
            id="colspan",
        ),
        pytest.param(
            "<tr><td colspan='1000'>A</td></tr><tr><td>1</td><td colspan='100%'>2</td></tr>",
            [["A", ""], ["1", "2"]],
            id="colspan wider than the table",
        ),
        pytest.param(
            "<tr><td rowspan='2'>A</td><td>1</td></tr><tr><td>2</td></tr><tr><td>B</td><td>3</td></tr>",
            [["A", "1"], ["", "2"], ["B", "3"]],
            id="rowspan",
        ),
        pytest.param(
            "<tbody><tr><th rowspan='0'>A</th><td>1</td></tr><tr><td>2</td></tr><tr><td>3</td></tr></tbody>"
            "<tbody><tr><th>B</th><td>4</td></tr></tbody>",
            [["A", "1"], ["", "2"], ["", "3"], ["B", "4"]],
            id="rowspan of zero covers the rest of the row group",
        ),
        pytest.param(
            "<tbody><tr><th rowspan='3'>A</th><td>1</td></tr><tr><td>2</td></tr></tbody>"
            "<tbody><tr><th>B</th><td>3</td></tr></tbody>",
            [["A", "1"], ["", "2"], ["B", "3"]],
            id="rowspan ends with the row group",
        ),
        pytest.param(
            "<thead><tr><th rowspan='2'>A</th><th>B</th></tr></thead><tr><td>1</td><td>2</td></tr>",
            [["A", "B"], ["1", "2"]],
            id="rowspan ends with the thead",
        ),
        pytest.param(
            "<tr><td colspan='0'>A</td><td>B</td></tr><tr><td>1</td><td>2</td></tr>",
            [["A", "B"], ["1", "2"]],
            id="colspan of zero",
        ),
        pytest.param(
            "<tr><td>1</td><td rowspan='4'>A</td></tr><tr><td colspan='2' rowspan='2'>B</td><td>2</td></tr>"
            "<tr><td>3</td></tr><tr><td>4</td><td>5</td></tr>",
            [["1", "A", ""], ["B", "", "2"], ["", "", "3"], ["4", "", "5"]],
            id="overlapping spans",
        ),
        pytest.param(
            "<tr><td><table><tr><td>x</td><td>y</td></tr></table></td><td>1</td></tr>",
            [["xy", "1"]],
            id="nested table",
        ),
        pytest.param("<tr></tr>", [], id="no cells"),
    ),
)
def test_parse_table_lays_out_cells_in_a_rectangular_grid(
    rows: str,
    expected: list[list[str]],
) -> None:
    from src.parsing.table_drawer import _parse_table

    table = BeautifulSoup(f"<table>{rows}</table>", "lxml").table

    assert _parse_table(table) == expected


@pytest.mark.unit
@pytest.mark.parametrize(
    "rows",
    (
        pytest.param(
            "<tr><th></th><th>A</th></tr><tr><th>x</th><td>1</td></tr>",
            id="column and row headers",
        ),
        pytest.param(
            "<tr><td>1</td><td>2</td></tr><tr><td colspan='2'>3</td></tr>",
            id="colspan",
        ),
    ),
)
def test_table_is_converted_to_png(rows: str) -> None:
    from src.parsing.table_drawer import _convert_table_to_png

    png = _convert_table_to_png(f"<table>{rows}</table>")

    assert png is not None
    with Image.open(BytesIO(png)) as image:
        assert image.format == "PNG"


@pytest.mark.unit
@pytest.mark.parametrize("html", ("<p>text</p>", "<table></table>"))
def test_nothing_is_drawn_without_cells(html: str) -> None:
    from src.parsing.table_drawer import _convert_table_to_png

    assert _convert_table_to_png(html) is None
