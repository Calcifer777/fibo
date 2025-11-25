import rdflib
import logging
from rdflib.namespace import OWL, RDF, RDFS
import os

# Set logging to ERROR/CRITICAL to reduce console noise for this step
logging.basicConfig(level=logging.ERROR)

FIBO_CATALOG_FILE = "LoadFIBODev.ttl"  # The file you uploaded
FIBO_CATALOG_FILE = "/home/calcifer/Desktop/LoadFIBODev.ttl"  # The file you uploaded

# 1. Check if the file exists (A good practice)
if not os.path.exists(FIBO_CATALOG_FILE):
    print(
        f"ERROR: The file '{FIBO_CATALOG_FILE}' was not found. Ensure it is in the current directory."
    )
else:
    # 2. Initialize the Graph and load the local manifest file
    g_manifest = rdflib.Graph()
    print(f"Loading local manifest file: {FIBO_CATALOG_FILE}...")
    g_manifest.parse(FIBO_CATALOG_FILE, format="ttl")

    # 3. Query for all owl:imports statements
    query = """
    PREFIX owl: <http://www.w3.org/2002/07/owl#>
    SELECT DISTINCT ?imported_uri
    WHERE {
      ?ontology_uri owl:imports ?imported_uri .
    }
    """

    imports = [str(row.imported_uri) for row in g_manifest.query(query)]

    print("\n--- Found Ontology Imports ---")
    print(f"Total imports found in the manifest: {len(imports)}")

    # 4. Print the list of imports
    for i, uri in enumerate(imports[:10]):
        print(f"Import {i+1}: {uri}")

    if len(imports) > 0:
        print(f"\nExample Target URI (for next step): {imports[0]}")

    # Store the full list of imports to a file for the next step
    with open("fibo_imports_list.txt", "w") as f:
        f.write("\n".join(imports))
