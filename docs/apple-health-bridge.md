# Apple Health AI Bridge: manual local import

[Apple Health AI Bridge](https://github.com/roian6/apple-health-ai-bridge) is a separate local receiver project by Chanhyo Jung. This optional integration imports two daily metrics into Apple Watch Health Monitor from the receiver's read-only JSON queries. No AI model, cloud service, or MCP client is required.

**Tested receiver:** [v1.3.0](https://github.com/roian6/apple-health-ai-bridge/tree/receiver-v1.3.0), Python 3.12 on Linux. This is a one-day manual import, not background synchronization. Other receiver versions, physical devices, and Windows or macOS execution have not been validated in this test.

| Bridge data | Monitor metric |
| --- | --- |
| Recorded asleep seconds (wake date), divided by 3600 | `sleep_hours` (hours) |
| Explicit resting-heart-rate observation | `resting_hr` (beats/minute) |

Ordinary heart-rate measurements are not reclassified as resting heart rate. Both queries must cover the same local day and timezone. Missing measurements remain absent; incomplete sleep evidence and conflicting resting-heart-rate candidates are skipped and reported. Truncated inputs, wrong units, or inconsistent dates stop the import.

## Try with synthetic data first

Install Bridge receiver v1.3.0 using its [official instructions](https://github.com/roian6/apple-health-ai-bridge/blob/receiver-v1.3.0/docs/reference/cli.md). Verify `health-bridge --version` reports `1.3.0`. Open a terminal at the Monitor repository root. You need Python 3.11 or newer and the receiver CLI available on PATH.

The following steps use a **new, isolated demonstration directory** and entirely synthetic records. Do not substitute your real database for this example.

```sh
mkdir bridge-demo
health-bridge ingest-fixture --db bridge-demo/bridge.db --input docs/examples/bridge/bridge-demo.synthetic.json
health-bridge query sleep-report --db bridge-demo/bridge.db --timezone UTC --local-date 2026-06-04 --reference-time 2026-06-08T04:00:00Z > bridge-demo/sleep.json
health-bridge query timeseries --db bridge-demo/bridge.db --types resting_heart_rate --start-time 2026-06-04T00:00:00Z --end-time 2026-06-05T00:00:00Z > bridge-demo/heart.json
HEALTH_DB=bridge-demo/monitor.db python -c "import core; core.init_db()"
```

Preview the import; the default is read-only for the Monitor database:

```sh
python bridge_import.py --sleep bridge-demo/sleep.json --heart bridge-demo/heart.json --db bridge-demo/monitor.db --day 2026-06-04 --timezone UTC
```

The preview should show two entries under `would_insert`, and no changes. Apply only to the demo database:

```sh
python bridge_import.py --sleep bridge-demo/sleep.json --heart bridge-demo/heart.json --db bridge-demo/monitor.db --day 2026-06-04 --timezone UTC --apply
```

Expected imported values: 7.0 hours of sleep and 60 beats/minute of resting heart rate. Run the exact apply command a second time: both entries should be `unchanged`, and no new rows should be inserted. Check tests with `python -m unittest discover -s tests -v`.

## Existing readings and source labels

The import creates only missing date/metric pairs. If a reading already exists, it leaves its value, unit, source, and timestamp untouched, even if the incoming value differs. Conflicts are reported by date and metric; the importer does not automatically overwrite, average or expose the raw conflicting values. New entries have the source label `apple_health_ai_bridge_v1.3.0` (adapter provenance, not the original device identity). The regular Monitor import path remains unchanged.

For your own records, back up the Monitor database first, query the receiver locally using its actual database, choose the intended IANA timezone, and compute UTC bounds from the local day's two midnights (not always 24 hours apart). Preview and inspect conflicts before applying. Keep the receiver and exported JSON private; the importer does not contact an AI service. Do not use `ingest-fixture` on a real receiver database.

## Attribution

The synthetic example is adapted from Bridge's public `health_bridge_batch_v1.synthetic.json` with one additional explicitly labeled synthetic resting-heart-rate observation. It is distributed with the [upstream Apache-2.0 license](examples/bridge/LICENSE.upstream.txt). Thanks to Chanhyo Jung for suggesting the read-only query path and insert-only handling. The integration prototype was developed with AI assistance.

See the [Bridge query contract](https://github.com/roian6/apple-health-ai-bridge/blob/receiver-v1.3.0/docs/reference/mcp.md) and [CLI reference](https://github.com/roian6/apple-health-ai-bridge/blob/receiver-v1.3.0/docs/reference/cli.md).
