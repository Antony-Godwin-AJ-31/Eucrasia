"""Medicine search and classification schemas."""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class MedicineSearchResult(BaseModel):
    id: str
    brand_name: str
    generic_name: str
    active_ingredients: str
    strength: str
    dosage_form: str
    manufacturer: Optional[str] = None
    regulatory_classification: str
    schedule_category: str
    requires_prescription: bool
    is_restricted: bool
    therapeutic_category: str = "General Care"
    subcategory: Optional[str] = None
    composition: Optional[str] = None
    pack_size: Optional[str] = None
    mrp_inr: Optional[float] = None
    indications: Optional[str] = None
    is_heavy_medication: bool = False
    status: str

    model_config = {"from_attributes": True}


class MedicineCatalogPage(BaseModel):
    items: List[MedicineSearchResult]
    total: int
    page: int
    page_size: int
    total_pages: int


class MedicineCategorySummary(BaseModel):
    category: str
    total: int
    otc_count: int
    rx_count: int
    heavy_count: int


class MedicineClassificationResult(BaseModel):
    id: str
    brand_name: str
    generic_name: str
    regulatory_classification: str
    schedule_category: str
    requires_prescription: bool
    is_restricted: bool
    is_heavy_medication: bool = False
    classification_source: Optional[str] = None
    can_order_directly: bool = False

    model_config = {"from_attributes": True}


class MedicineDetail(BaseModel):
    id: str
    brand_name: str
    generic_name: str
    active_ingredients: str
    strength: str
    dosage_form: str
    manufacturer: Optional[str] = None
    regulatory_classification: str
    schedule_category: str
    requires_prescription: bool
    is_restricted: bool
    therapeutic_category: str = "General Care"
    subcategory: Optional[str] = None
    composition: Optional[str] = None
    pack_size: Optional[str] = None
    mrp_inr: Optional[float] = None
    indications: Optional[str] = None
    is_heavy_medication: bool = False
    search_aliases: Optional[str] = None
    status: str
    classification_source: Optional[str] = None
    last_verified_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
