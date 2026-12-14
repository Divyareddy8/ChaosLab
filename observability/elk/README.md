# ELK logging (included as an optional Compose profile)

The control plane persists events in SQLite and, when the ELK profile is enabled, also forwards each event as JSON to Logstash. Logstash indexes events in Elasticsearch; Kibana provides search and dashboards.

Start ELK (requires extra RAM; allocate at least 4 GB to Docker):
```bash
docker compose --profile elk up --build -d
```
Open Elasticsearch http://localhost:9200 and Kibana http://localhost:5601. In Kibana, create a data view `chaoslab-*` using `@timestamp`. If you do not need ELK running continuously, use the normal Compose stack and enable it only for the demonstration.
