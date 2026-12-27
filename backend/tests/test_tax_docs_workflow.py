# test_tax_docs_workflow.py - Verifies taxation, documents, and workflow constraints and explicit failure states.
from apps.documents.models import Document, DocumentVersion
from apps.taxation.models import (
    DocumentSequence,
    ExternalTaxDocument,
    ExternalTaxStatus,
    TaxRate,
)
from apps.workflow.models import ApprovalDecision, WorkflowDefinition


def test_taxation_documents_and_workflow_constraints() -> None:
    assert "UNKNOWN" in ExternalTaxStatus.values
    assert "REGISTERED_NOT_POSTED" in ExternalTaxStatus.values
    assert "etax_source_kind_uniq" in {c.name for c in ExternalTaxDocument._meta.constraints}
    assert "tax_rate_non_negative" in {c.name for c in TaxRate._meta.constraints}
    assert "dseq_scope_uniq" in {c.name for c in DocumentSequence._meta.constraints}
    assert "docs_org_id_uniq" in {c.name for c in Document._meta.constraints}
    assert "docv_org_doc_ver_uniq" in {c.name for c in DocumentVersion._meta.constraints}
    assert "wf_cfg_code_uniq" in {c.name for c in WorkflowDefinition._meta.constraints}
    assert "apdec_step_uniq" in {c.name for c in ApprovalDecision._meta.constraints}
