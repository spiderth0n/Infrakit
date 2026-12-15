# Local Docker Compose stack

```bash
docker compose up -d      # nginx on http://localhost:8080, Postgres on 127.0.0.1:5432
docker compose down -v
```

Set `POSTGRES_PASSWORD` in your shell to override the local default.
