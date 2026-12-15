# MonPG Index Advisor

Find matching index layouts and rank PostgreSQL indexes by size and observed use.

[Download index-advisor.psql](https://github.com/devopzoneeood/monpg-index-advisor/releases/latest/download/index-advisor.psql) and inspect it. Use a fresh psql session with your normal connection settings.

```sh
psql -X -d mydb -f index-advisor.psql
psql -X -d mydb -v json=on -f index-advisor.psql > report.json
```

## Triage

Inspect the largest rows first. For example, if a 3 GB index has zero recorded scans and a sibling in same_layout_as, compare their dependencies, usage on replicas and plans across a full business cycle. Count each pair once. The size is main-fork bytes, never a savings estimate. No DDL is generated.

The report includes eligible physical indexes in the connected database, including those with scans. Matching compares table, access method, keys, INCLUDE boundary, collation, operator classes, order flags and relation options. Expression and partial indexes get usage data only. Unique, constraint, clustered, replica identity, attached partition indexes and invalid indexes are excluded. Inspect definitions separately for operator-class parameters and storage choices.

Zero scans can follow a reset, recent creation or missing collection. The database reset time can be null and individual resets may be newer. Disabled track_counts in this session or missing statistics yield unknown. An empty array means no eligible indexes. Object names appear in output.

## Operations

The script runs a read-only transaction with a 10 second statement timeout and a 1 second lock timeout. It sends no telemetry. Check the psql exit status before reading JSON. Errors stop the script. JSON schema version 1 contains a UTC sampled_at timestamp and a rows array. Treat reports as internal data.

Run `python3 tests/matrix.py` with Docker to reproduce the PostgreSQL 13–18 tests in disposable, network-isolated containers. Pass a single major version to narrow the run. Only the report belongs on your monitored server.

## Türkçe

[index-advisor.psql dosyasını indir](https://github.com/devopzoneeood/monpg-index-advisor/releases/latest/download/index-advisor.psql) ve incele. Yukarıdaki komutta mydb yerine veritabanı adını yaz. İkinci komut JSON raporu üretir. Aynı yapıdaki indeksleri ve tarama kaydı olmayan indeksleri boyuta göre listeler. Silme kararı vermeden önce istatistiklerin ne zaman sıfırlandığını, dönemsel sorguları ve diğer sunucuları kontrol et.

[PostgreSQL License](LICENSE) · [MonPG Doctor](https://github.com/devopzoneeood/monpg-doctor)
