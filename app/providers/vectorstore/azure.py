"""Azure adapter for the vectorstore port: NOT NEEDED.

Since decision D-019 the vectors live in PostgreSQL (pgvector), so the real adapter is `pgvector`
(app/providers/vectorstore/pgvector.py): select it with ADAPTERS__VECTORSTORE=pgvector. This file stays only because
every port has an `azure` file by convention; it explains the choice instead of pretending to be an Azure AI Search client.
"""
IS_FAKE = False


def create():
    raise NotImplementedError("There is no Azure vector store: use ADAPTERS__VECTORSTORE=pgvector (decision D-019).")
