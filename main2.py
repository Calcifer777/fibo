import rdflib
import logging
import os
import sys

# Set logging to ERROR to suppress rdflib's verbose DEBUG/INFO output
# and only print critical issues.
logging.basicConfig(level=logging.ERROR)

# --- Setup ---
IMPORTS_LIST_FILE = "fibo_imports_list.txt"

# Load the list of imports generated in Step 1
try:
    with open(IMPORTS_LIST_FILE, "r") as f:
        # Load and clean the list of URIs, skipping empty lines
        imports = [line.strip() for line in f.readlines() if line.strip()]
except FileNotFoundError:
    print(f"FATAL: The file '{IMPORTS_LIST_FILE}' was not found.")
    print("Ensure you ran the code from the previous step which generates this file.")
    sys.exit(1)

# Initialize the final, complete graph
g_full = rdflib.Graph()
success_count = 0
total_imports = len(imports)

print(f"\n--- Starting Iterative Load of {total_imports} Modules ---")
print(
    "This process will report the final triple count and any modules that failed to load."
)
print(f"Starting triple count: {len(g_full)}")

# --- Iterative Loading ---
for i, uri in enumerate(imports):
    if not uri:
        continue  # Skip if the line is somehow empty

    # Use a temporary graph for each module load to isolate parsing errors.
    g_temp = rdflib.Graph()

    try:
        # We explicitly tell it to parse the remote URI and expect Turtle format
        g_temp.parse(uri, format="ttl")

        # Merge the successfully loaded temporary graph into the main graph
        g_full += g_temp
        success_count += 1

        # Print progress every 10 modules or at the very end
        if (i + 1) % 10 == 0 or (i + 1) == total_imports:
            print(
                f"Progress: Loaded {i + 1}/{total_imports} modules. Current triple count: {len(g_full)}"
            )

    except Exception as e:
        # CRITICAL: Print the exact URI and error for debugging
        print(f"\n!!! FAILURE on Module {i+1}/{total_imports} !!!")
        print(f"URI: {uri}")
        print(f"Error Type: {type(e).__name__}")
        print(f"Error Details: {e}")
        print("------------------------------\n")

# --- Final Check ---
print("\n--- Final Summary ---")
print(f"Successfully loaded {success_count} out of {total_imports} modules.")

final_triple_count = len(g_full)
print(f"Total Triples Loaded: {final_triple_count}")

if success_count < total_imports:
    print(
        "\nACTION REQUIRED: Please check the output above for '!!! FAILURE' messages."
    )
    print(
        "The specific error details (e.g., HTTP 404, HTTP 500, or a parser error) next to the failed URI will tell you exactly why the automatic import failed in the first place."
    )
    print("This issue is likely due to a network configuration or server-side issue.")
elif final_triple_count > 1000:
    print(
        "\nSUCCESS: The graph is now loaded! You can proceed to generate embeddings for the OntologyRAG pattern."
    )

# Save the resulting graph to a single file for future use
EXTS = [
    ("nt", "nt"),
    ("turtle", "ttl"),
]
OUTPUT_FILE = "fibo_full_loaded_graph"
print(f"\nSerializing the resulting graph to {OUTPUT_FILE}...")
for fmt, ext in EXTS:
    try:
        g_full.serialize(destination=f"{OUTPUT_FILE}.{ext}", format=fmt)
        print(f"Serialization complete. File saved as {fmt}")
    except Exception as e:
        print(f"Failed to save the graph: {e}")
