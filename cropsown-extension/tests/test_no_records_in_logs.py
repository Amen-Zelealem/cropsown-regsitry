"""Register records hold farmers' names, IDs and mobile numbers: the domain services never log them."""
import ast
from pathlib import Path

SERVICES = Path(__file__).resolve().parents[1] / "src/openg2p_registry_cropsown_extension/register_domain/services"
RECORDS = {"records", "active_records", "record", "payload", "change_payload", "rows", "row"}


def test_no_log_call_is_given_a_record():
    for path in SERVICES.glob("*.py"):
        for call in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                    and isinstance(call.func.value, ast.Name) and call.func.value.id == "_logger"):
                continue
            given = [*call.args[1:], *(part.value for part in ast.walk(call.args[0])
                                       if isinstance(part, ast.FormattedValue))]
            logged = {value.id for value in given if isinstance(value, ast.Name)}
            assert not logged & RECORDS, f"{path.name}:{call.lineno} logs {logged & RECORDS}"
