"""Medicine catalog browse, FTS5 search, and classification API endpoints."""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text, case
from typing import List, Optional
import math

from app.db.session import get_db
from app.schemas.medicine import (
    MedicineSearchResult,
    MedicineDetail,
    MedicineClassificationResult,
    MedicineCatalogPage,
    MedicineCategorySummary,
)
from app.services.medicine_classification import search_medicines
from app.models.medicine import Medicine, MedicineStatus, RegulatoryClassification, ScheduleCategory
from app.core.cache import app_cache

router = APIRouter()


@router.get("", response_model=MedicineCatalogPage)
@router.get("/", response_model=MedicineCatalogPage)
async def browse_medicines(
    q: Optional[str] = Query(default=None, description="Search query across brand, generic, composition, manufacturer"),
    category: Optional[str] = Query(default=None, description="Therapeutic category filter"),
    prescription_type: str = Query(default="all", description="all | otc | rx | heavy"),
    prescription_filter: Optional[str] = Query(default=None, description="Alias for prescription_type"),
    schedule: Optional[str] = Query(default=None, description="none | schedule_h | schedule_h1 | schedule_x"),
    dosage_form: Optional[str] = Query(default=None, description="Dosage form filter"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Browse and filter the full Indian production medicine catalog."""
    q_clean = (q or "").strip()
    effective_pt = (prescription_filter or prescription_type or "all").lower()
    cache_key = f"medicines:browse:{q_clean.lower()}:{category or 'all'}:{effective_pt}:{schedule or 'all'}:{dosage_form or 'all'}:{page}:{page_size}"
    cached = await app_cache.get(cache_key)
    if cached is not None:
        return cached

    offset = (page - 1) * page_size
    conditions = ["m.status = 'ACTIVE'"]
    params: dict = {"limit": page_size, "offset": offset}

    if category and category.lower() != "all":
        conditions.append("m.therapeutic_category = :category")
        params["category"] = category

    pt = effective_pt
    if pt == "otc":
        conditions.append("m.requires_prescription = 0 AND m.is_restricted = 0")
    elif pt == "rx":
        conditions.append("m.requires_prescription = 1")
    elif pt == "heavy":
        conditions.append("m.is_heavy_medication = 1")

    if schedule and schedule.lower() != "all":
        sched_map = {
            "otc": "NONE",
            "none": "NONE",
            "schedule_h": "SCHEDULE_H",
            "schedule_h1": "SCHEDULE_H1",
            "schedule_x": "SCHEDULE_X",
        }
        if schedule.lower() in sched_map:
            conditions.append("m.schedule_category = :sched")
            params["sched"] = sched_map[schedule.lower()]

    if dosage_form and dosage_form.lower() != "all":
        conditions.append("m.dosage_form = :dosage_form")
        params["dosage_form"] = dosage_form

    where_sql = " AND ".join(conditions)

    if q_clean:
        tokens = [t for t in "".join(c if c.isalnum() else " " for c in q_clean).split() if t]
        fts_query = " ".join(f"{tok}*" for tok in tokens) if tokens else None
        if fts_query:
            params["fts_query"] = fts_query
            count_sql = f"""
                SELECT COUNT(*)
                FROM medicines_fts f
                JOIN medicines m ON m.id = f.medicine_id
                WHERE f.medicines_fts MATCH :fts_query AND {where_sql}
            """
            rows_sql = f"""
                SELECT m.id
                FROM medicines_fts f
                JOIN medicines m ON m.id = f.medicine_id
                WHERE f.medicines_fts MATCH :fts_query AND {where_sql}
                ORDER BY bm25(medicines_fts), m.brand_name ASC
                LIMIT :limit OFFSET :offset
            """
            total = (await db.execute(text(count_sql), params)).scalar() or 0
            id_rows = [r[0] for r in (await db.execute(text(rows_sql), params)).fetchall()]
        else:
            total = 0
            id_rows = []
    else:
        count_sql = f"SELECT COUNT(*) FROM medicines m WHERE {where_sql}"
        rows_sql = f"""
            SELECT m.id
            FROM medicines m
            WHERE {where_sql}
            ORDER BY m.brand_name ASC
            LIMIT :limit OFFSET :offset
        """
        total = (await db.execute(text(count_sql), params)).scalar() or 0
        id_rows = [r[0] for r in (await db.execute(text(rows_sql), params)).fetchall()]

    items_out: List[dict] = []
    if id_rows:
        meds_res = await db.execute(select(Medicine).where(Medicine.id.in_(id_rows)))
        med_by_id = {m.id: m for m in meds_res.scalars().all()}
        for mid in id_rows:
            med = med_by_id.get(mid)
            if med:
                items_out.append(MedicineSearchResult.model_validate(med).model_dump())

    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    payload = {
        "items": items_out,
        "total": int(total),
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
    await app_cache.set(cache_key, payload, ttl_seconds=120)
    return payload


@router.get("/categories", response_model=List[MedicineCategorySummary])
async def get_medicine_categories(db: AsyncSession = Depends(get_db)):
    """Return all therapeutic categories with live OTC, Rx, and Heavy counts."""
    cache_key = "medicines:categories:v1"
    cached = await app_cache.get(cache_key)
    if cached is not None:
        return cached

    sql = text("""
        SELECT
            therapeutic_category,
            COUNT(*) AS total,
            SUM(CASE WHEN requires_prescription = 0 AND is_restricted = 0 THEN 1 ELSE 0 END) AS otc_count,
            SUM(CASE WHEN requires_prescription = 1 THEN 1 ELSE 0 END) AS rx_count,
            SUM(CASE WHEN is_heavy_medication = 1 THEN 1 ELSE 0 END) AS heavy_count
        FROM medicines
        WHERE status = 'ACTIVE'
        GROUP BY therapeutic_category
        ORDER BY total DESC
    """)
    rows = (await db.execute(sql)).fetchall()
    payload = [
        MedicineCategorySummary(
            category=row[0] or "General Care",
            total=int(row[1] or 0),
            otc_count=int(row[2] or 0),
            rx_count=int(row[3] or 0),
            heavy_count=int(row[4] or 0),
        ).model_dump()
        for row in rows
    ]
    await app_cache.set(cache_key, payload, ttl_seconds=600)
    return payload


@router.get("/search", response_model=List[MedicineSearchResult])
async def search(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    """Fast FTS5 search across brand name, generic name, composition, and manufacturer."""
    cache_key = f"medicines:search:v2:{q.lower().strip()}:{limit}"
    cached = await app_cache.get(cache_key)
    if cached is not None:
        return cached

    results = await search_medicines(q, db, limit=limit)
    serialized = [MedicineSearchResult.model_validate(m).model_dump() for m in results]
    await app_cache.set(cache_key, serialized, ttl_seconds=300)
    return serialized


@router.get("/{medicine_id}", response_model=MedicineDetail)
async def get_medicine(medicine_id: str, db: AsyncSession = Depends(get_db)):
    """Get full medicine details by ID."""
    cache_key = f"medicines:detail:v2:{medicine_id}"
    cached = await app_cache.get(cache_key)
    if cached is not None:
        return cached

    med = await db.get(Medicine, medicine_id)
    if not med:
        raise HTTPException(status_code=404, detail="Medicine not found")

    serialized = MedicineDetail.model_validate(med).model_dump()
    await app_cache.set(cache_key, serialized, ttl_seconds=600)
    return serialized


@router.get("/{medicine_id}/classification", response_model=MedicineClassificationResult)
async def get_classification(medicine_id: str, db: AsyncSession = Depends(get_db)):
    """Get regulatory classification for a medicine."""
    cache_key = f"medicines:classification:v2:{medicine_id}"
    cached = await app_cache.get(cache_key)
    if cached is not None:
        return cached

    med = await db.get(Medicine, medicine_id)
    if not med:
        raise HTTPException(status_code=404, detail="Medicine not found")

    can_order = (
        med.regulatory_classification == RegulatoryClassification.NON_PRESCRIPTION_ELIGIBLE
        and not med.is_restricted
    )

    result = MedicineClassificationResult(
        id=med.id,
        brand_name=med.brand_name,
        generic_name=med.generic_name,
        regulatory_classification=med.regulatory_classification.value,
        schedule_category=med.schedule_category.value,
        requires_prescription=med.requires_prescription,
        is_restricted=med.is_restricted,
        is_heavy_medication=med.is_heavy_medication,
        classification_source=med.classification_source,
        can_order_directly=can_order,
    ).model_dump()
    await app_cache.set(cache_key, result, ttl_seconds=600)
    return result
