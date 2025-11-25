import json
import rdflib
import re
from rdflib.namespace import OWL, RDFS, RDF, XSD, SKOS
import sys

# Define the file to load. Use the file containing your full, loaded graph when ready.
ONTOLOGY_FILE = "fibo_full_loaded_graph.ttl"
# 1. Initialize the Graph and Load the Ontology
g = rdflib.Graph()
try:
    g.parse(ONTOLOGY_FILE, format="ttl")
    print(f"Graph loaded successfully from {ONTOLOGY_FILE}. Triples: {len(g)}")
except Exception as e:
    print(f"Error loading graph: {e}")
    sys.exit(1)

embeddable_components = []

# Define the constants for filtering and enrichment
DEPRECATED_TRIPLE = (OWL.deprecated, rdflib.Literal("true", datatype=XSD.boolean))
SCHEMA_TYPES = [OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, RDF.Property]
cmns_av = rdflib.Namespace("https://www.omg.org/spec/Commons/AnnotationVocabulary/")


# Function to get the local name from a URI
def get_local_name(uri):
    # Extracts the last part of the URI after '#' or '/'
    return re.split(r"[#/]", str(uri))[-1]


print("\n--- Generating Embeddable Components (Final JSON Output Version) ---")
blank_node_count = 0
structural_blank_node_count = 0

# 2. Iterate and Extract Components
# Renamed variables for readability: subject, property, object
for subject, property_uri, object_uri in g.triples((None, RDF.type, None)):
    if object_uri in SCHEMA_TYPES:
        # --- FILTERS ---
        # Filter 1: Skip Blank Nodes (Anonymous Resources)
        if isinstance(subject, rdflib.BNode):
            blank_node_count += 1
            continue

        # Filter 2: Skip Deprecated
        if (subject, *DEPRECATED_TRIPLE) in g:
            continue

        component_uri = str(subject)

        # 3. Retrieve Metadata (Robustly handling multi-valued properties)

        # Raw Annotations (will be joined from multi-valued triples)
        labels = [str(obj) for obj in g.objects(subject, RDFS.label)]
        label = " ".join(labels)

        comments_raw = [str(obj) for obj in g.objects(subject, RDFS.comment)]
        comment = " ".join(comments_raw)  # 'comment' is the raw rdfs:comment text

        definitions_raw = [str(obj) for obj in g.objects(subject, SKOS.definition)]
        skos_definition = " ".join(definitions_raw)

        notes_raw = [str(obj) for obj in g.objects(subject, cmns_av.explanatoryNote)]
        explanatory_note = " ".join(notes_raw)

        # 4. ENRICHMENT LOGIC & DEFINITION COMBINATION

        # Combine rdfs:comment and skos:definition into a single 'definition' field
        definition = comment
        if skos_definition:
            if definition:
                # If both exist, combine them (rdfs:comment is often less formal)
                definition = f"{definition} (Formal Definition: {skos_definition})"
            else:
                definition = skos_definition

        # CRITICAL ENRICHMENT: If the component has no label, use the local name
        local_name = get_local_name(component_uri)
        if not label:
            label = local_name
            # If still no definition, use the local name as a basic definition
            if not definition:
                definition = f"The schema component named '{local_name}'."

        # Structural Enrichment: Add Super-Property/Class Information to Explanatory Note
        sub_of_list = []
        for obj in g.objects(subject, RDFS.subPropertyOf):
            if isinstance(obj, rdflib.BNode):
                structural_blank_node_count += 1
                continue
            sub_of_list.append(get_local_name(obj))

        # If not a property, check for named sub-classes (skip blank nodes)
        if not sub_of_list:
            for obj in g.objects(subject, RDFS.subClassOf):
                if isinstance(obj, rdflib.BNode):
                    structural_blank_node_count += 1
                    continue
                sub_of_list.append(get_local_name(obj))

        if sub_of_list:
            # Determine if it's a Property or Class and create the text
            type_text = (
                "sub-property"
                if object_uri
                in [OWL.ObjectProperty, OWL.DatatypeProperty, RDF.Property]
                else "sub-class"
            )

            structure_text = (
                f"Hierarchy: Is a {type_text} of: {', '.join(sub_of_list)}."
            )

        # Filter 3: Skip components with no descriptive text after enrichment
        if not label and not definition and not explanatory_note:
            continue

        # 5. Construct the component_text string using the specified format
        component_text = (
            f"{label} [{local_name}({', '.join(sub_of_list)})]: {definition}\n"
            f"{explanatory_note}\n"
            f"{comment}"  # Note: 'comment' here is the raw rdfs:comment text
        ).strip()

        # 6. Store the result using the requested dictionary structure
        component_type = get_local_name(object_uri)

        embeddable_components.append(
            {
                "name": local_name,
                "label": label,
                "uri": component_uri,
                "type": component_type,
                "definition": definition,
                "explanatory_note": explanatory_note,
                "comment": comment,
                "text_for_embedding": component_text,
            }
        )

# 7. Print Summary and Save to JSON
OUTPUT_FILENAME = "extracted_fibo_components.json"

with open(OUTPUT_FILENAME, "w", encoding="utf-8") as f:
    json.dump(embeddable_components, f, ensure_ascii=False, indent=4)

print("\n--- Summary ---")
print(f"Total Blank Nodes Skipped: {blank_node_count}")
print(
    f"Total **Active, Descriptive** Components Extracted: {len(embeddable_components)}"
)
print(f"Successfully saved extracted components to '{OUTPUT_FILENAME}'")
