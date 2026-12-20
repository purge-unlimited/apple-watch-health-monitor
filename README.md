# Connect Your Wearable to an AI Agent

Created by **unlimited**

Project and collaboration inquiries: [sz4275138@gmail.com](mailto:sz4275138@gmail.com).

**Your watch knows how you slept. Your AI can also know you were traveling.**

![30-second illustrated demo using synthetic sleep and resting heart rate measurements and a dated travel note](docs/media/demo.gif)

Connect the watch or fitness band you already use to a local AI agent for long-term health monitoring. Give the agent two kinds of evidence: measurements from your wearable and dated notes you choose to share. It can put changes in sleep or resting heart rate alongside events such as a trip, a late work week, or a change in training.

[Try it with Apple Watch](docs/apple-watch.md) · [Propose another wearable](https://github.com/purge-unlimited/apple-watch-health-monitor/issues/new?template=wearable-integration.md)

## How it works

Wearable export → daily measurements → local SQLite database → dashboard and reports

Selected notes → the same local timeline → optional context-aware agent report

The dashboard compares observations with your recent baseline. A scheduled job can generate regular reports. The optional context report brings together recent measurements and up to ten dated notes. It can use a small local model through a loopback endpoint. If the model is unavailable, a rule-based report shows both sources so you can compare them yourself. Notes are added by hand today. Retrieval from an agent's longer-term memory is a direction for future contributions.

## Integration lessons

- **Agree on dates and units first.** Check one day against the source app. Document which timezone defines a day, how overnight sleep is dated, and how the source measures HRV. Map fields only when their meaning and units agree.
- **Test replays and late updates.** The database currently keeps one value per date and metric. A later import can replace an earlier value for that pair. Avoid mixing competing sources for a metric until there is a clear precedence rule.
- **Check when data last arrived.** A wearable may stop syncing while old readings remain visible. Carry dates into reports and verify freshness before interpreting a trend.
- **Keep the evidence traceable.** Cite the measurement dates and note IDs. A note about travel can supply context for shorter sleep. The overlap alone cannot establish why sleep changed. Forecasts would need to be recorded and evaluated against later observations.
- **Share context deliberately.** Start with a short note the user selects. Keep it out of the ordinary dashboard, API, scheduled report, and notifications. If you extend the project to retrieve conversation memory, make the selected items visible and removable.

## Manual Apple Health Bridge import

The optional [Bridge integration guide](docs/apple-health-bridge.md) shows how to import daily sleep duration and resting heart rate from [Apple Health AI Bridge](https://github.com/roian6/apple-health-ai-bridge) locally, preserving existing readings. Try the synthetic-data example first.

## Help connect another wearable

Apple Watch is the first working integration. If you use another watch or band, open an issue with the export format you can obtain, a synthetic example, and a field-and-unit mapping. A small parser and a test for duplicate imports are enough to start. The existing storage, trend analysis, and reporting pipeline can then be reused.

## License

[MIT](LICENSE)
