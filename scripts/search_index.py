"""Creates the Azure AI Search index for ADAPTERS__VECTORSTORE=azure (safe to run again).

Run: python -m scripts.search_index
Needs AZURE_SEARCH_ENDPOINT and AZURE_SEARCH_KEY (and optionally AZURE_SEARCH_INDEX). Prints the index name, never a key.
"""
from app.providers.vectorstore import azure


def main() -> int:
    store = azure.create()
    store.ensure_index()
    print(f"index ready: {store.index}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
