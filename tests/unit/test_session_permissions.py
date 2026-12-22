"""The screens ask for operation names, so the signed-in view must carry what the contract allows the role."""
from app.core.contract import operations
from app.modules.auth import service


def test_a_lead_gets_the_admin_screen_operations():
    held = service.session_view({"user_id": "u-lead", "role": "lead", "name": "L"})["permissions"]
    for name in ("getConfigValue", "putConfigValue", "listUsers", "listCertifications", "listContacts"):
        assert name in held


def test_nobody_gets_an_operation_the_contract_refuses():
    for role in ("customer", "engineer", "lead"):
        held = service.session_view({"user_id": "u", "role": role, "name": "N"})["permissions"]
        for name, operation in operations().items():
            assert (name in held) == (role in operation["roles"]), (role, name)
