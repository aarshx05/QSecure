"""Q-Secure | backend/services/scan_service.py"""
import sys, os, json
from datetime import datetime, timezone

# Add scanner package to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from extensions import db
from models.scan import ScanResult, CBOMEntry, PQCLabel
from models.asset import Asset
import scanner as sc

def run_scan(asset: Asset, initiated_by: int = None, mock: bool = False) -> ScanResult:
    result_obj = sc.scan(asset.hostname, asset.port, mock=mock)
    data = result_obj.to_dict()

    qs = data.get("quantum_score") or {}
    scan = ScanResult(
        asset_id=asset.id,
        scan_data=json.dumps(data),
        quantum_score=qs.get("overall_score", 0),
        extended_risk_score=data.get("extended_risk_score", 0),
        label=qs.get("label", "NOT_QUANTUM_SAFE"),
        tier=qs.get("tier", "CRITICAL"),
        cyber_rating=qs.get("cyber_rating", 0),
        attack_surface_rating=data.get("attack_surface_rating", "CRITICAL"),
        scan_status=data.get("scan_status", "SUCCESS"),
        is_mock=data.get("is_mock", True),
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        initiated_by=initiated_by,
    )
    db.session.add(scan)
    db.session.flush()

    # Store CBOM entries
    for entry in data.get("cbom", []):
        cbom = CBOMEntry(
            scan_id=scan.id, asset_id=asset.id,
            entry_id=entry.get("entry_id",""),
            component_type=entry.get("component_type",""),
            algorithm=entry.get("name",""),
            key_size=entry.get("key_size",0),
            quantum_risk=entry.get("quantum_risk","HIGH"),
            migration_priority=entry.get("migration_priority","HIGH"),
            replacement=entry.get("recommended_replacement",""),
            nist_standard=entry.get("nist_fips_standard"),
            notes=entry.get("notes",""),
        )
        db.session.add(cbom)

    # Auto-issue PQC label
    label_val = qs.get("label", "NOT_QUANTUM_SAFE")
    lbl = PQCLabel(
        asset_id=asset.id, scan_id=scan.id,
        label=label_val, issued_by=initiated_by,
    )
    db.session.add(lbl)
    db.session.commit()
    return scan


def run_batch_scan(assets: list, initiated_by: int = None, mock: bool = False) -> list:
    return [run_scan(a, initiated_by, mock) for a in assets]
