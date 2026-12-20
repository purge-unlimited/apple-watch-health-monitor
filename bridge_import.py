"""Local, opt-in Bridge v1.3.0 JSON import; never alters existing observations."""
import argparse
import json
import math
import sqlite3
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import core

SOURCE="apple_health_ai_bridge_v1.3.0"

def timestamp(s):
    if not isinstance(s,str) or not s.endswith("Z"):
        raise ValueError("Expected UTC timestamp")
    return datetime.fromisoformat(s[:-1]+"+00:00")

def number(v):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0:
        raise ValueError("Invalid observation")
    return float(v)

def plan(sleep, heart, day, zone):
    day=date.fromisoformat(day)
    tz=ZoneInfo(zone)
    rows, excluded=[],[]
    if sleep.get("timezone")!=zone or sleep.get("local_date")!=day.isoformat():
        raise ValueError("Sleep date or timezone mismatch")
    if sleep.get("truncated") is not False or heart.get("truncated") is not False:
        raise ValueError("Truncated or missing completeness flag; no import")
    if sleep.get("status")=="recorded" and sleep.get("recorded_asleep_seconds") is not None:
        if sleep.get("unknown_duration_period_count") != 0 or sleep.get("incomplete_evidence_period_count") != 0:
            excluded.append("sleep_hours: incomplete evidence")
        else:
            rows.append((day.isoformat(),"sleep_hours",number(sleep["recorded_asleep_seconds"])/3600))
    else: excluded.append("sleep_hours: no eligible recorded duration")
    start=datetime.combine(day,datetime.min.time(),tzinfo=tz).astimezone(timezone.utc)
    end=datetime.combine(day+timedelta(days=1),datetime.min.time(),tzinfo=tz).astimezone(timezone.utc)
    period=heart.get("period",{})
    if timestamp(period.get("start"))!=start or timestamp(period.get("end"))!=end:
        raise ValueError("Heart query bounds do not match requested local day")
    if heart.get("requested_types")!=["resting_heart_rate"]:
        raise ValueError("Expected explicit resting heart rate query")
    if not isinstance(heart.get("points"),list):
        raise ValueError("Missing points list")
    vals=set()
    for p in heart["points"]:
        if p.get("type_code")!="resting_heart_rate":
            raise ValueError("Unexpected metric")
        if p.get("unit") not in ("count/min","bpm"):
            raise ValueError("Unexpected resting-HR unit")
        if not start<=timestamp(p.get("start_time"))<end:
            raise ValueError("Point outside local day")
        meta=p.get("metadata",{})
        if meta.get("calendar_day") not in (None,day.isoformat()):
            raise ValueError("Conflicting calendar_day metadata")
        v=number(p.get("value"))
        if v==0:
            raise ValueError("Invalid zero resting-HR")
        vals.add(v)
    if len(vals)==1: rows.append((day.isoformat(),"resting_hr",vals.pop()))
    elif vals: excluded.append("resting_hr: conflicting daily candidates")
    else: excluded.append("resting_hr: no reading")
    return rows,excluded

def import_rows(db,rows,apply=False):
    path=Path(db).resolve(strict=True)
    if not path.is_file(): raise ValueError("Existing monitor database required")
    conn=sqlite3.connect(path.as_uri()+("?mode=rw" if apply else "?mode=ro"),uri=True)
    report={"inserted":[],"would_insert":[],"unchanged":[],"conflicts":[]}
    try:
        conn.execute("BEGIN IMMEDIATE" if apply else "BEGIN")
        for day,key,val in rows:
            old=conn.execute("SELECT value,unit FROM metrics WHERE date=? AND key=?",(day,key)).fetchone()
            label={"date":day,"key":key}
            if old is not None:
                report["unchanged" if old[0]==val and old[1]==core.UNITS[key] else "conflicts"].append(label)
            elif apply:
                c=conn.execute("INSERT INTO metrics(date,key,value,unit,source,updated_at) VALUES(?,?,?,?,?,?) ON CONFLICT(date,key) DO NOTHING",
                    (day,key,val,core.UNITS[key],SOURCE,core.now_iso()))
                if c.rowcount!=1: raise RuntimeError("Concurrent conflict; rolled back")
                report["inserted"].append(label)
            else: report["would_insert"].append(label)
        conn.commit()
        return report
    except Exception:
        conn.rollback()
        raise
    finally: conn.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sleep",required=True,type=Path)
    p.add_argument("--heart",required=True,type=Path)
    p.add_argument("--db",required=True,type=Path)
    p.add_argument("--day",required=True)
    p.add_argument("--timezone",required=True)
    p.add_argument("--apply",action="store_true",help="Insert missing observations; default read-only preview")
    a=p.parse_args()
    rows,excluded=plan(json.loads(a.sleep.read_text(encoding="utf-8")),json.loads(a.heart.read_text(encoding="utf-8")),a.day,a.timezone)
    report=import_rows(a.db,rows,a.apply)
    report["excluded"]=excluded
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
