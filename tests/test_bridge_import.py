import copy, json, os, sqlite3, tempfile, unittest, sys, subprocess
from pathlib import Path
import core
from bridge_import import plan, import_rows
DAY="2026-06-04"
SLEEP={"timezone":"UTC","local_date":DAY,"status":"recorded","recorded_asleep_seconds":25200,"unknown_duration_period_count":0,"incomplete_evidence_period_count":0,"truncated":False}
HEART={"period":{"start":DAY+"T00:00:00Z","end":"2026-06-05T00:00:00Z"},"requested_types":["resting_heart_rate"],"truncated":False,"points":[{"type_code":"resting_heart_rate","unit":"count/min","start_time":DAY+"T12:00:00Z","value":60,"metadata":{}}]}
class BridgeImport(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"demo.db"
        self.prior=core.DB_PATH
        core.DB_PATH=str(self.path)
        core.init_db()
    def tearDown(self):
        core.DB_PATH=self.prior
        self.tmp.cleanup()
    def rows(self):
        return sqlite3.connect(self.path).execute("SELECT * FROM metrics ORDER BY date,key").fetchall()
    def test_plan(self):
        self.assertEqual(plan(SLEEP, HEART, DAY,"UTC"), ([(DAY,"sleep_hours",7.0),(DAY,"resting_hr",60.0)],[]))
    def test_preview_no_write(self):
        rows,_=plan(SLEEP,HEART,DAY,"UTC")
        before=self.path.read_bytes()
        self.assertEqual(len(import_rows(self.path, rows)["would_insert"]),2)
        self.assertEqual(self.path.read_bytes(),before)
    def test_replay_and_conflict(self):
        core.ingest({"date":DAY,"metrics":{"sleep_hours":8},"source":"original"})
        before=self.rows()[0]
        rows,_=plan(SLEEP,HEART,DAY,"UTC")
        r=import_rows(self.path, rows, True)
        self.assertEqual([x["key"] for x in r["inserted"]],["resting_hr"])
        self.assertEqual([x["key"] for x in r["conflicts"]],["sleep_hours"])
        self.assertIn(before,self.rows())
        after=self.rows()
        self.assertEqual(len(import_rows(self.path,rows,True)["inserted"]),0)
        self.assertEqual(self.rows(),after)
    def test_conflicting_hr(self):
        p=copy.deepcopy(HEART)
        p["points"].append(dict(p["points"][0],value=62))
        rows,excluded=plan(SLEEP,p,DAY,"UTC")
        self.assertEqual(len(rows),1)
        self.assertIn("conflicting",excluded[0])
    def test_absent_missing(self):
        s=dict(SLEEP,status="no_eligible_periods",recorded_asleep_seconds=None)
        h=dict(HEART,points=[])
        self.assertEqual(plan(s,h,DAY,"UTC")[0],[])
    def test_incomplete(self):
        s=dict(SLEEP,incomplete_evidence_period_count=1)
        self.assertEqual(plan(s,HEART,DAY,"UTC")[0],[(DAY,"resting_hr",60.0)])
    def test_truncation(self):
        for s,h in [(dict(SLEEP,truncated=True),HEART),(SLEEP,dict(HEART,truncated=True))]:
            with self.assertRaises(ValueError): plan(s,h,DAY,"UTC")
    def test_bad_units_or_nonfinite(self):
        for patch in [{"unit":"kg"},{"value":float("nan")},{"type_code":"heart_rate"}]:
            p=copy.deepcopy(HEART)
            p["points"][0].update(patch)
            with self.assertRaises(ValueError): plan(SLEEP,p,DAY,"UTC")
    def test_timezone_mismatch(self):
        with self.assertRaises(ValueError): plan(SLEEP,HEART,DAY,"Asia/Shanghai")
    def test_actual_cli(self):
        args=[sys.executable,"bridge_import.py","--db",str(self.path),"--day",DAY,"--timezone","UTC"]
        for name, data in [("sleep",SLEEP),("heart",HEART)]:
            p=Path(self.tmp.name)/(name+".json")
            p.write_text(json.dumps(data))
            args.extend(["--"+name,str(p)])
        self.assertEqual(len(json.loads(subprocess.check_output(args))["would_insert"]),2)
        self.assertEqual(self.rows(),[])
        self.assertEqual(len(json.loads(subprocess.check_output(args+["--apply"]))["inserted"]),2)
if __name__=="__main__": unittest.main()
