from services.classifier_service import classify_document
from services.table_service import extract_table
from services.extractor_service import extract_entities
from services.workflow_service import extract_workflow
from services.formula_service import extract_formula

from services.form_service import extract_form

ROUTES = {
    "table_document": extract_table,
    "application_form": extract_form,
    "medical_record": extract_form,
    
    
    "letter": classify_document,
    "workflow": extract_workflow,
    "math_document": extract_formula,
    "other": classify_document
    
}

def process_document(image_url):

    classification = classify_document(
        image_url
    )

    doc_type = classification.get(
        "document_type",
        "other"
    )

    handler = ROUTES.get(
        doc_type,
        classify_document
    )

    return handler(image_url)