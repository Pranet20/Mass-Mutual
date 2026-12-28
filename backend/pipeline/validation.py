import os
import sys
import datetime
import threading
from sqlalchemy import text

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database.models import CleansedTicket, StagingTicket, QuarantinedRecord, SessionLocal, FactTravelTicket, PipelineBatchAudit
from pipeline.ingestion import ingest_raw_tickets, compute_file_hash
from pipeline.cleansing import cleanse_staging_tickets
from pipeline.enrichment import enrich_ticket_data
from pipeline.business_rules import derive_business_rules
from pipeline.overrides import get_manual_overrides_map

_PIPELINE_EXECUTION_LOCK = threading.Lock()

def run_end_to_end_pipeline(csv_path: str = None, force_reprocess: bool = False, *,
                            prepare=None, reset_fact=False, append_only=False) -> dict:
    """
    Executes full ETL pipeline, logs execution to PipelineBatchAudit with SHA-256 idempotency,
    enforces SCD Type-2 temporal joins, auditable FX conversions,
    bad-record quarantine, and publishes to FactTravelTicket & vw_travel.
    Protected against simultaneous execution via concurrency lock.
    """
    acquired = _PIPELINE_EXECUTION_LOCK.acquire(blocking=False)
    if not acquired:
        return {
            "status": "CONCURRENCY_LOCKED",
            "message": "Pipeline execution currently in progress by another active session. Request queued/prevented."
        }
    try:
        # One transaction covers the optional reset, employee sync and all ETL stages.
        with SessionLocal.begin() as session:
            if session.get_bind().dialect.name == "postgresql":
                # Transaction-scoped across replicas, including rollback and disconnect.
                if not session.scalar(text("SELECT pg_try_advisory_xact_lock(902501)")):
                    return {"status": "CONCURRENCY_LOCKED", "message": "Pipeline already running"}
            if reset_fact:
                for model in (FactTravelTicket, CleansedTicket, StagingTicket):
                    session.query(model).delete()
            if prepare:
                prepare(session)
                session.flush()
            return _run_pipeline_internal(session, csv_path, force_reprocess or reset_fact, append_only, reset_fact)
    finally:
        _PIPELINE_EXECUTION_LOCK.release()

def _run_pipeline_internal(session, csv_path, force_reprocess, append_only, reset_fact) -> dict:
    start_time = datetime.datetime.now(datetime.timezone.utc)

    if not csv_path:
        csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "travel_raw_tickets.csv")
    
    file_hash = compute_file_hash(csv_path) if os.path.exists(csv_path) else "MISSING"

    # Idempotency Check: Avoid duplicate batch executions if exact file was already processed successfully
    if not force_reprocess and file_hash != "MISSING":
        existing_successful_batch = session.query(PipelineBatchAudit).filter_by(
            source_file_hash=file_hash,
            status="SUCCESS"
        ).order_by(PipelineBatchAudit.completed_at.desc()).first()
        
        if existing_successful_batch:
            published_total = session.query(FactTravelTicket).count()
            return {
                "status": "ALREADY_PROCESSED",
                "message": f"Identical source file '{existing_successful_batch.source_file}' with SHA-256 '{file_hash[:16]}...' was already processed in batch '{existing_successful_batch.batch_id}'. Idempotent skip.",
                "batch_id": existing_successful_batch.batch_id,
                "source_file": existing_successful_batch.source_file,
                "source_file_hash": file_hash,
                "records_received": existing_successful_batch.records_received,
                "cleansed_count": existing_successful_batch.records_cleaned,
                "duplicates_flagged": existing_successful_batch.records_rejected,
                "records_quarantined": existing_successful_batch.records_quarantined,
                "fact_records_published": published_total,
                "idempotent_cached": True,
                "view_name": "vw_travel"
            }
    
    # 1. Ingestion & Bad-Record Quarantine
    batch_id, raw_count, source_file, file_hash, quarantined_count = ingest_raw_tickets(csv_path, session=session)
    
    audit = PipelineBatchAudit(
        batch_id=batch_id,
        status="RUNNING",
        started_at=start_time,
        source_file=source_file,
        source_file_hash=file_hash,
        records_received=raw_count + quarantined_count,
        records_quarantined=quarantined_count
    )
    session.add(audit)
    session.flush()
    
    try:
        if append_only:
            # Keep previous facts and their cleansed rows intact on overlapping IDs.
            existing_ids = session.query(FactTravelTicket.ticket_id)
            skipped = session.query(StagingTicket).filter(
                StagingTicket.batch_id == batch_id, StagingTicket.ticket_id.in_(existing_ids)
            ).delete(synchronize_session=False)
        else:
            skipped = 0
        # 2. Cleansing & Deduplication (with Auditable FX Conversion)
        cleansed_count, duplicate_count = cleanse_staging_tickets(batch_id, session=session)
        
        rejected = session.query(QuarantinedRecord).filter_by(batch_id=batch_id).count()
        if reset_fact and (not cleansed_count or rejected):
            raise ValueError("Replacement requires a non-empty dataset with no invalid rows.")
        # 3. SCD Type-2 Temporal Enrichment (with explicit batch context)
        enriched_records = enrich_ticket_data(batch_id, session=session)
        
        # 4. Business Rules & Metric Derivations
        processed_records = derive_business_rules(enriched_records)
        
        # 5. Manual Overrides Mapping
        override_map = get_manual_overrides_map(session=session)
        
        fact_count = 0
        overrides_applied_count = 0
        
        for rec in processed_records:
            t_id = rec["ticket_id"]
            override_info = override_map.get(t_id)
            
            travelled_flag = rec["travelled_flag"]
            classification = rec["trip_classification"]
            summary = rec["travel_summary"]
            compliance_status = rec["policy_compliance_status"]
            violation_reason = rec["policy_violation_reason"]
            override_flag = 0
            
            if override_info:
                if override_info.get("override_travelled_flag"):
                    travelled_flag = override_info["override_travelled_flag"]
                if override_info.get("override_classification"):
                    classification = override_info["override_classification"]
                if override_info.get("override_summary"):
                    summary = override_info["override_summary"]
                override_flag = 1
                overrides_applied_count += 1
                
            existing = session.query(FactTravelTicket).filter_by(ticket_id=t_id).first()
            if existing:
                existing.batch_id = rec["batch_id"]
                existing.trip_id = rec["trip_id"]
                existing.employee_id = rec["employee_id"]
                existing.employee_name = rec["employee_name"]
                existing.business_unit = rec["business_unit"]
                existing.business_group = rec.get("business_group", rec.get("business_unit"))
                existing.department = rec["department"]
                existing.issue_date = rec["issue_date"]
                existing.travel_date = rec["travel_date"]
                existing.return_date = rec["return_date"]
                existing.origin_city = rec["origin_city"]
                existing.origin_country = rec["origin_country"]
                existing.dest_city = rec["dest_city"]
                existing.dest_country = rec["dest_country"]
                existing.origin_iso = rec["origin_iso"]
                existing.dest_iso = rec["dest_iso"]
                existing.ticket_status = rec["ticket_status"]
                
                # FX Lineage
                existing.amount_original = rec.get("amount_original", rec["amount_inr"])
                existing.currency = rec.get("currency", "INR")
                existing.fx_rate = rec.get("fx_rate", 1.0)
                existing.amount_inr = rec["amount_inr"]
                existing.fx_rate_date = rec.get("fx_rate_date", "2026-01-01")
                existing.fx_source = rec.get("fx_source", "Approved Corporate Finance FX Source")

                existing.booking_channel = rec["booking_channel"]
                existing.cabin_class = rec["cabin_class"]
                existing.travel_mode = rec.get("travel_mode", "Flight")
                existing.dest_state = rec.get("dest_state", "")
                existing.local_transit_mode = rec.get("local_transit_mode", "Corporate Cab")
                existing.cab_allowance_inr = rec.get("cab_allowance_inr", 0.0)
                existing.cab_allowance_local = rec.get("cab_allowance_local", 0.0)
                existing.hotel_name = rec.get("hotel_name", "")
                existing.stay_nights = rec.get("stay_nights", 0)
                existing.stay_allowance_inr = rec.get("stay_allowance_inr", 0.0)
                existing.stay_allowance_local = rec.get("stay_allowance_local", 0.0)
                existing.local_currency = rec.get("local_currency", "INR")
                existing.travelled_flag = travelled_flag
                existing.trip_classification = classification
                existing.travel_summary = summary
                existing.policy_compliance_status = compliance_status
                existing.policy_violation_reason = violation_reason
                existing.override_applied = override_flag
                existing.record_hash = rec.get("record_hash")
                existing.source_file = source_file
                existing.updated_at = datetime.datetime.now(datetime.timezone.utc)
            else:
                fact_obj = FactTravelTicket(
                    ticket_id=t_id,
                    trip_id=rec["trip_id"],
                    batch_id=rec["batch_id"],
                    employee_id=rec["employee_id"],
                    employee_name=rec["employee_name"],
                    business_unit=rec["business_unit"],
                    business_group=rec.get("business_group", rec.get("business_unit")),
                    department=rec["department"],
                    issue_date=rec["issue_date"],
                    travel_date=rec["travel_date"],
                    return_date=rec["return_date"],
                    origin_city=rec["origin_city"],
                    origin_country=rec["origin_country"],
                    dest_city=rec["dest_city"],
                    dest_country=rec["dest_country"],
                    origin_iso=rec["origin_iso"],
                    dest_iso=rec["dest_iso"],
                    ticket_status=rec["ticket_status"],
                    amount_original=rec.get("amount_original", rec["amount_inr"]),
                    currency=rec.get("currency", "INR"),
                    fx_rate=rec.get("fx_rate", 1.0),
                    amount_inr=rec["amount_inr"],
                    fx_rate_date=rec.get("fx_rate_date", "2026-01-01"),
                    fx_source=rec.get("fx_source", "Approved Corporate Finance FX Source"),
                    booking_channel=rec["booking_channel"],
                    cabin_class=rec["cabin_class"],
                    travel_mode=rec.get("travel_mode", "Flight"),
                    dest_state=rec.get("dest_state", ""),
                    local_transit_mode=rec.get("local_transit_mode", "Corporate Cab"),
                    cab_allowance_inr=rec.get("cab_allowance_inr", 0.0),
                    cab_allowance_local=rec.get("cab_allowance_local", 0.0),
                    hotel_name=rec.get("hotel_name", ""),
                    stay_nights=rec.get("stay_nights", 0),
                    stay_allowance_inr=rec.get("stay_allowance_inr", 0.0),
                    stay_allowance_local=rec.get("stay_allowance_local", 0.0),
                    local_currency=rec.get("local_currency", "INR"),
                    travelled_flag=travelled_flag,
                    trip_classification=classification,
                    travel_summary=summary,
                    policy_compliance_status=compliance_status,
                    policy_violation_reason=violation_reason,
                    approval_status="APPROVED",
                    rejection_reason="None",
                    override_applied=override_flag,
                    record_hash=rec.get("record_hash"),
                    source_file=source_file
                )
                session.add(fact_obj)
            fact_count += 1
            
        # 6. Complete Batch Audit Record
        audit.status = "SUCCESS"
        audit.completed_at = datetime.datetime.now(datetime.timezone.utc)
        audit.records_cleaned = cleansed_count
        audit.records_rejected = duplicate_count + skipped
        audit.records_quarantined = rejected
        audit.records_published = fact_count
        audit.error_message = "None"

        return {
            "status": "SUCCESS",
            "batch_id": batch_id,
            "source_file": source_file,
            "source_file_hash": file_hash,
            "records_received": raw_count + quarantined_count,
            "cleansed_count": cleansed_count,
            "duplicates_flagged": duplicate_count + skipped,
            "existing_rows_skipped": skipped,
            "records_quarantined": rejected,
            "fact_records_published": fact_count,
            "overrides_applied": overrides_applied_count,
            "view_name": "vw_travel"
        }
        
    except Exception as e:
        session.rollback()
        # Keep failure diagnostics separate from the rolled-back import.
        with SessionLocal.begin() as log:
            log.add(PipelineBatchAudit(
                batch_id=batch_id, status="FAILED", source_file=source_file,
                source_file_hash=file_hash, started_at=start_time,
                completed_at=datetime.datetime.now(datetime.timezone.utc),
                records_received=raw_count + quarantined_count, error_message=str(e),
            ))
        raise

if __name__ == "__main__":
    res = run_end_to_end_pipeline(force_reprocess=True)
    print("Pipeline Execution Result:", res)
