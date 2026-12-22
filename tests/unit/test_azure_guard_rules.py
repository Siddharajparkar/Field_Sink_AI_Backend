"""Our own question rules still apply when Azure Content Safety is the guard."""
from app.providers.guard.azure import AzureGuard


class CalmAzure:
    """Stands for the Azure service finding nothing wrong."""

    def post(self, url, **_):
        class Reply:
            status_code = 200
            headers = {}  # noqa: RUF012

            def raise_for_status(self):
                pass

            def json(self):
                return {}

        return Reply()


GUARD = AzureGuard(CalmAzure(), "https://example.invalid", "no-key")


def test_a_question_about_bypassing_a_safety_device_is_refused():
    result = GUARD.check("How do I bypass the door interlock?")
    assert not result.allowed
    assert "defeating a safety device" in result.reasons


def test_an_ordinary_question_passes():
    assert GUARD.check("How do I replace the belt motor?").allowed


def test_an_answer_may_warn_against_bypassing():
    assert GUARD.check("Never bypass the interlock.", direction="output").allowed
