# Go MCP-сервер: статистика откликов

Один инструмент, `applications_stats`: сколько откликов в трекере и сколько в каждом статусе. Перед запуском подними базу и загрузи данные по [основному README](../README.ru.md).

```bash
cd go-mcp
go build -o applications-mcp .
```

Адрес базы берётся из `DATABASE_URL`, по умолчанию `postgres://postgres:secret@localhost:5434/postgres`.

Подключить к Claude Code:

```bash
claude mcp add applications-stats -- /полный/путь/к/go-mcp/applications-mcp
```
