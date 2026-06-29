from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class NodeStatus(str, Enum):
    ACTIVE = "active"
    EXPANDED = "expanded"
    CLINICIAN_CONFIRMED = "clinician_confirmed"
    CLINICIAN_REJECTED = "clinician_rejected"
    NEEDS_MORE_EVIDENCE = "needs_more_evidence"
    RULED_DOWN = "ruled_down"


class NodeType(str, Enum):
    CASE = "case"
    DIAGNOSTIC_CATEGORY = "diagnostic_category"
    POSSIBILITY = "possibility"


class Evidence(BaseModel):
    id: str = Field(default_factory=lambda: f"ev_{uuid4().hex[:10]}")
    text: str
    source: str = "clinician"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ClinicianNote(BaseModel):
    id: str = Field(default_factory=lambda: f"note_{uuid4().hex[:10]}")
    text: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ReasoningNode(BaseModel):
    node_id: str = Field(default_factory=lambda: f"node_{uuid4().hex[:10]}")
    parent_id: Optional[str] = None
    label: str
    type: NodeType
    status: NodeStatus = NodeStatus.ACTIVE
    supporting_evidence: List[str] = Field(default_factory=list)
    contradicting_evidence: List[str] = Field(default_factory=list)
    missing_evidence: List[str] = Field(default_factory=list)
    clinician_notes: List[ClinicianNote] = Field(default_factory=list)
    confidence: str = "medium"
    children: List["ReasoningNode"] = Field(default_factory=list)


class AuditEvent(BaseModel):
    id: str = Field(default_factory=lambda: f"audit_{uuid4().hex[:10]}")
    action: str
    detail: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ClinicalCase(BaseModel):
    case_id: str = Field(default_factory=lambda: f"case_{uuid4().hex[:10]}")
    chief_complaint: str
    symptoms: str = ""
    vitals: str = ""
    labs: str = ""
    clinical_note: str = ""
    evidence: List[Evidence] = Field(default_factory=list)
    root: ReasoningNode
    audit: List[AuditEvent] = Field(default_factory=list)


class CreateCaseRequest(BaseModel):
    chief_complaint: str
    symptoms: str = ""
    vitals: str = ""
    labs: str = ""
    clinical_note: str = ""


class AddEvidenceRequest(BaseModel):
    text: str
    source: str = "clinician"


class EditNodeRequest(BaseModel):
    label: Optional[str] = None
    status: Optional[NodeStatus] = None
    clinician_note: Optional[str] = None


class ReportResponse(BaseModel):
    case_id: str
    summary: str
    active_possibilities: List[str]
    ruled_down: List[str]
    missing_evidence: List[str]
    clinician_edits: List[str]


CaseStore = Dict[str, ClinicalCase]

