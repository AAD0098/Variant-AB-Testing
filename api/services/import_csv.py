"""Strict bounded CSV ingestion contract (synthetic or real pseudonymous users)."""
import csv
import io
from math import isfinite


def parse_csv(data):
    if len(data) > 180_000:
        raise ValueError("CSV exceeds 180,000 characters")
    try:
        reader = csv.DictReader(io.StringIO(data.lstrip("\ufeff"), newline=""), strict=True)
        required = {"user_id", "event_id", "event_type"}
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames) or not required.issubset(reader.fieldnames) or set(reader.fieldnames)-required-{"value"}:
            raise ValueError("CSV columns must be user_id,event_id,event_type and optional value")
        rows = []
        for i, row in enumerate(reader, 2):
            if len(rows) >= 500:
                raise ValueError("At most 500 data rows per import")
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"Row {i}: incorrect number of columns")
            user, event_id, event_type = (row[k].strip() for k in ("user_id","event_id","event_type"))
            if not user or any(len(s) > 200 for s in (user,event_id,event_type)):
                raise ValueError(f"Row {i}: invalid user or event identifier")
            if bool(event_id) != bool(event_type):
                raise ValueError(f"Row {i}: event_id and event_type must both be populated or both empty")
            try:
                value = float(row.get("value") or 1)
            except ValueError:
                raise ValueError(f"Row {i}: invalid value") from None
            if not isfinite(value) or value < 0:
                raise ValueError(f"Row {i}: value must be finite and nonnegative")
            rows.append({"user_id":user,"event_id":event_id,"event_type":event_type,"value":value})
    except csv.Error as exc:
        raise ValueError("Malformed CSV") from exc
    if not rows:
        raise ValueError("CSV contains no data rows")
    return rows
