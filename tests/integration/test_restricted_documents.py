"""A restricted document opens to an engineer only with every certificate it needs, unexpired."""
from sqlalchemy import text

from app.db.rls import RlsContext
from app.modules.retrieval import service
from tests.integration.test_ticket_api import api  # noqa: F401  (the fixture)


def test_certificate_opens_a_restricted_section(api):  # noqa: F811
    _client, engine, _hdr = api
    with engine.begin() as c:
        c.execute(text("INSERT INTO kb.documents (doc_id, doc_type, title, product_id, version, content_hash, "
                       "acl_role, status, required_certs) VALUES ('sb-1', 'bulletin', 'HV', 'm', '1', 'h', "
                       "'restricted', 'active', 'C-RAD;C-SD')"))
        c.execute(text("INSERT INTO kb.chunks (chunk_id, doc_id, section_ref, chunk_text, content_hash, acl_role) "
                       "VALUES ('sb-1:1', 'sb-1', '1', 'torque the connector', 'h', 'restricted')"))
        c.execute(text("INSERT INTO svc.certifications (cert_code, name) VALUES ('C-RAD', 'r'), ('C-SD', 's')"))
    engineer = RlsContext(role="engineer", user_id="u-e1", engineer_id="e-1")

    def reads(ctx):
        return service.get_section(engine, ctx, "sb-1:1") is not None

    def give(cert, expires):
        with engine.begin() as c:
            c.execute(text("INSERT INTO svc.engineer_certifications (engineer_id, cert_code, expires_on) "
                           "VALUES ('e-1', :c, CAST(:x AS date))"), {"c": cert, "x": expires})

    assert not reads(engineer)
    give("C-RAD", "2099-01-01")
    assert not reads(engineer)  # both are needed
    give("C-SD", "2020-01-01")
    assert not reads(engineer)  # expired
    with engine.begin() as c:
        c.execute(text("UPDATE svc.engineer_certifications SET expires_on = DATE '2099-01-01'"))
    assert reads(engineer)
    assert service.cleared_documents(engine, engineer) == {"sb-1"}
    assert reads(RlsContext(role="lead")) and not reads(RlsContext(role="customer"))
