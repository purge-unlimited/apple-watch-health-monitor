# Apple Watch and iPhone setup

This is the first working implementation of [Connect Your Wearable to an AI Agent](../README.md). It supports Apple Health data exported through Health Auto Export and daily JSON from an iOS Shortcut.

## Run the sample first

Install Python 3.11 or later. From the repository root, paste these PowerShell commands into a fresh terminal. They isolate the demo from your usual database and import folders.

```powershell
$demo = Join-Path ([IO.Path]::GetTempPath()) ("wearable-demo-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $demo | Out-Null
$env:HEALTH_DB = Join-Path $demo "demo.db"
$env:HEALTH_IMPORT_DIR = $demo
$env:HEALTH_MQTT_CONFIG = Join-Path $demo "mqtt_config.json"
$env:HEALTH_PORT = "8124"
python -c "import core; from datetime import date, timedelta; core.init_db(); [core.ingest({'date': (date.today() - timedelta(days=offset)).isoformat(), 'source': 'synthetic-demo', 'metrics': {'sleep_hours': sleep, 'resting_hr': hr}}) for offset, sleep, hr in [(2, 7.8, 58), (1, 6.7, 61), (0, 5.9, 64)]]"
python context_notes.py add (Get-Date -Format yyyy-MM-dd)
```

At the prompt enter: “I traveled this week and went to bed later than usual.” Then run:

```powershell
python context_notes.py report
python server.py
```

The rule-based report displays the recent measurements and the dated note together. An available local model is asked to cite the measurement dates and note ID, and describe the overlap as possible context. The current reports are in Chinese.

Open http://127.0.0.1:8124/ to view the synthetic dashboard. The summary at http://127.0.0.1:8124/api/summary?days=7 shows all three dates. Stop the server with Ctrl+C. To remove the note, use `python context_notes.py list` and `python context_notes.py delete <id>`. Close the demo terminal before connecting your actual export.

## Connect Apple Health

- **JSON folder.** Set `HEALTH_IMPORT_DIR` to a dedicated directory before starting the service. Configure Health Auto Export to write JSON there, directly or through a synced folder. The service scans about once a minute and moves successfully imported files to `processed/`.
- **HTTP.** Send JSON to `POST /ingest` with the content type `application/json`. See [the synthetic payload](../sample_payload.json) for the daily format. The service binds to loopback and has no built-in authentication. For access from a phone, use an authenticated private route.
- **MQTT.** Install the optional dependency with `python -m pip install -r requirements.txt`. Copy `mqtt_config.example.json` to `mqtt_config.json`, set your broker and topic, and restart. Keep the real configuration out of version control.

Verify one exported day against Apple Health before enabling recurring delivery. In the flat daily format, use `sleep_hours` in hours, `resting_hr` in beats per minute, `hrv` in milliseconds, and `steps` as a count. Confirm which measurements the exporter actually supplies.

## Run it day to day

- `python daily_report.py` writes the ordinary report. Schedule it with Task Scheduler or cron if you want automatic runs. This path uses measurement data without context notes.
- The default model endpoint is `http://127.0.0.1:1234/v1` and the default model ID is `qwen3-8b`. Set `HEALTH_LLM_API` and `HEALTH_LLM_MODEL` to match your setup. Context reports print to the terminal and only submit notes to a loopback model endpoint. Use a local model server that you control.
- Keep SQLite files, exports, generated reports, and configuration outside version control. Keep synthetic and real imports in separate databases.
- Run `python -m unittest discover -s tests -v` to verify the implementation.
