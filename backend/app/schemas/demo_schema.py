from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DemoScenarioItem(BaseModel):
    scenario_key: str
    title: str
    clinical_focus: str
    expected_triage: str
    patient_template: Dict[str, Any]
    consultation_template: Dict[str, Any]
    sample_cds_payload: Dict[str, Any]
    seeded: bool = False
    patient_id: Optional[int] = None
    consultation_id: Optional[int] = None


class DemoScenariosListResponse(BaseModel):
    total: int
    scenarios: List[DemoScenarioItem]


class DemoSeedCasesResponse(BaseModel):
    created_patients: int
    existing_patients: int
    created_consultations: int
    scenarios: List[DemoScenarioItem] = Field(default_factory=list)
