from app.schemas.line_item import LineItem
from evals.run_eval import is_correct

TRUE_LINES = [
    {"description": "Design", "quantity": 3, "unit_price": 20, "amount": 60},
    {"description": "Hosting", "quantity": 2, "unit_price": 20, "amount": 40},
]


def lines(*rows):
    return [LineItem(**row) for row in rows]


def test_matching_lines_are_correct():
    assert is_correct("line_items", lines(*TRUE_LINES), TRUE_LINES)


def test_wording_differences_do_not_count():
    reworded = [{**TRUE_LINES[0], "description": "Web design"}, TRUE_LINES[1]]
    assert is_correct("line_items", lines(*reworded), TRUE_LINES)


def test_wrong_number_is_incorrect():
    wrong = [{**TRUE_LINES[0], "quantity": 4, "unit_price": 15}, TRUE_LINES[1]]
    assert not is_correct("line_items", lines(*wrong), TRUE_LINES)


def test_missing_line_is_incorrect():
    assert not is_correct("line_items", lines(TRUE_LINES[0]), TRUE_LINES)