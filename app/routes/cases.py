from fastapi import APIRouter, HTTPException

from app.models import (
    AddEvidenceRequest,
    AuditEvent,
    CaseStore,
    ClinicalCase,
    ClinicianNote,
    CreateCaseRequest,
    EditNodeRequest,
    Evidence,
    ReportResponse,
)
from app.services.reasoning import (
    apply_evidence,
    create_root,
    expand_node,
    find_node,
    flatten_tree,
    initial_branches,
    remove_node,
)

router = APIRouter(prefix="/cases", tags=["cases"])
cases: CaseStore = {}


@router.post("", response_model=ClinicalCase)
def create_case(payload: CreateCaseRequest) -> ClinicalCase:
    root = initial_branches(create_root(payload.chief_complaint))
    case = ClinicalCase(
        chief_complaint=payload.chief_complaint,
        symptoms=payload.symptoms,
        vitals=payload.vitals,
        labs=payload.labs,
        clinical_note=payload.clinical_note,
        root=root,
        audit=[AuditEvent(action="case_created", detail=payload.chief_complaint)],
    )
    cases[case.case_id] = case
    return case


@router.get("/{case_id}", response_model=ClinicalCase)
def get_case(case_id: str) -> ClinicalCase:
    return _get_case(case_id)


@router.get("/{case_id}/tree")
def get_tree(case_id: str):
    return _get_case(case_id).root


@router.post("/{case_id}/expand-node/{node_id}", response_model=ClinicalCase)
def expand_case_node(case_id: str, node_id: str) -> ClinicalCase:
    case = _get_case(case_id)
    node = find_node(case.root, node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    expand_node(node)
    case.audit.append(AuditEvent(action="node_expanded", detail=node.label))
    return case


@router.post("/{case_id}/add-evidence", response_model=ClinicalCase)
def add_evidence(case_id: str, payload: AddEvidenceRequest) -> ClinicalCase:
    case = _get_case(case_id)
    evidence = Evidence(text=payload.text, source=payload.source)
    case.evidence.append(evidence)
    apply_evidence(case.root, evidence)
    case.audit.append(AuditEvent(action="evidence_added", detail=payload.text))
    return case


@router.post("/{case_id}/edit-node/{node_id}", response_model=ClinicalCase)
def edit_node(case_id: str, node_id: str, payload: EditNodeRequest) -> ClinicalCase:
    case = _get_case(case_id)
    node = find_node(case.root, node_id)
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")

    if payload.label is not None:
        node.label = payload.label
    if payload.status is not None:
        node.status = payload.status
    if payload.clinician_note:
        node.clinician_notes.append(ClinicianNote(text=payload.clinician_note))

    case.audit.append(AuditEvent(action="node_edited", detail=node.label))
    return case


@router.delete("/{case_id}/nodes/{node_id}", response_model=ClinicalCase)
def delete_node(case_id: str, node_id: str) -> ClinicalCase:
    case = _get_case(case_id)
    if node_id == "root" or not remove_node(case.root, node_id):
        raise HTTPException(status_code=404, detail="Node not found")
    case.audit.append(AuditEvent(action="node_deleted", detail=node_id))
    return case


@router.get("/{case_id}/audit")
def get_audit(case_id: str):
    return _get_case(case_id).audit


@router.post("/{case_id}/generate-report", response_model=ReportResponse)
def generate_report(case_id: str) -> ReportResponse:
    case = _get_case(case_id)
    nodes = flatten_tree(case.root)
    active = [node.label for node in nodes if node.status in {"active", "expanded"}]
    ruled_down = [
        node.label
        for node in nodes
        if node.status in {"clinician_rejected", "ruled_down"} or node.contradicting_evidence
    ]
    missing = sorted({item for node in nodes for item in node.missing_evidence})
    edits = [event.detail for event in case.audit if event.action in {"node_edited", "node_deleted"}]
    return ReportResponse(
        case_id=case.case_id,
        summary=f"{case.chief_complaint}. Evidence items: {len(case.evidence)}.",
        active_possibilities=active,
        ruled_down=ruled_down,
        missing_evidence=missing,
        clinician_edits=edits,
    )


def _get_case(case_id: str) -> ClinicalCase:
    case = cases.get(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case
