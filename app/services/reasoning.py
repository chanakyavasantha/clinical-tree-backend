from typing import Optional

from app.models import Evidence, NodeStatus, NodeType, ReasoningNode


def create_root(chief_complaint: str) -> ReasoningNode:
    return ReasoningNode(
        node_id="root",
        label=chief_complaint,
        type=NodeType.CASE,
        confidence="n/a",
    )


def initial_branches(root: ReasoningNode) -> ReasoningNode:
    root.children = [
        ReasoningNode(
            parent_id=root.node_id,
            label="Cardiac possibility",
            type=NodeType.DIAGNOSTIC_CATEGORY,
            supporting_evidence=["chest pain"],
            missing_evidence=["ECG", "cardiac history", "serial troponin"],
        ),
        ReasoningNode(
            parent_id=root.node_id,
            label="Respiratory possibility",
            type=NodeType.DIAGNOSTIC_CATEGORY,
            supporting_evidence=["shortness of breath"],
            missing_evidence=["chest X-ray", "D-dimer", "WBC"],
        ),
        ReasoningNode(
            parent_id=root.node_id,
            label="Gastrointestinal possibility",
            type=NodeType.DIAGNOSTIC_CATEGORY,
            missing_evidence=["GERD history", "abdominal exam"],
        ),
        ReasoningNode(
            parent_id=root.node_id,
            label="Musculoskeletal / anxiety possibility",
            type=NodeType.DIAGNOSTIC_CATEGORY,
            missing_evidence=["pain reproducibility", "stress history"],
        ),
    ]
    root.status = NodeStatus.EXPANDED
    return root


def expand_node(node: ReasoningNode) -> ReasoningNode:
    if node.children:
        return node

    label = node.label.lower()
    if "cardiac" in label:
        node.children = [
            ReasoningNode(
                parent_id=node.node_id,
                label="Angina",
                type=NodeType.POSSIBILITY,
                supporting_evidence=["chest pain", "smoker"],
                missing_evidence=["ECG", "cardiac history"],
                confidence="medium",
            ),
            ReasoningNode(
                parent_id=node.node_id,
                label="Myocardial infarction",
                type=NodeType.POSSIBILITY,
                supporting_evidence=["chest pain"],
                missing_evidence=["serial troponin", "ECG"],
                confidence="medium",
            ),
        ]
    elif "respiratory" in label:
        node.children = [
            ReasoningNode(
                parent_id=node.node_id,
                label="Pulmonary embolism consideration",
                type=NodeType.POSSIBILITY,
                supporting_evidence=["shortness of breath"],
                missing_evidence=["D-dimer", "CTA chest", "risk factors"],
                confidence="medium",
            ),
            ReasoningNode(
                parent_id=node.node_id,
                label="Pneumonia consideration",
                type=NodeType.POSSIBILITY,
                missing_evidence=["chest X-ray", "WBC", "fever history"],
                confidence="low",
            ),
        ]
    else:
        node.children = [
            ReasoningNode(
                parent_id=node.node_id,
                label=f"{node.label} - focused consideration",
                type=NodeType.POSSIBILITY,
                missing_evidence=["targeted history", "exam finding"],
                confidence="low",
            )
        ]

    node.status = NodeStatus.EXPANDED
    return node


def apply_evidence(root: ReasoningNode, evidence: Evidence) -> None:
    text = evidence.text.lower()
    for node in flatten_tree(root):
        label = node.label.lower()
        if "troponin negative" in text and "myocardial infarction" in label:
            node.contradicting_evidence.append(evidence.text)
            node.confidence = "low"
            node.status = NodeStatus.NEEDS_MORE_EVIDENCE
        elif "gerd" in text and "gastrointestinal" in label:
            node.supporting_evidence.append(evidence.text)
            node.confidence = "medium"
        elif "spo2" in text and "respiratory" in label:
            node.supporting_evidence.append(evidence.text)
        elif "smoker" in text and ("cardiac" in label or "angina" in label):
            node.supporting_evidence.append(evidence.text)


def flatten_tree(root: ReasoningNode) -> list[ReasoningNode]:
    nodes = [root]
    for child in root.children:
        nodes.extend(flatten_tree(child))
    return nodes


def find_node(root: ReasoningNode, node_id: str) -> Optional[ReasoningNode]:
    for node in flatten_tree(root):
        if node.node_id == node_id:
            return node
    return None


def remove_node(root: ReasoningNode, node_id: str) -> bool:
    for node in flatten_tree(root):
        original_count = len(node.children)
        node.children = [child for child in node.children if child.node_id != node_id]
        if len(node.children) != original_count:
            return True
    return False
