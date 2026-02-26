# Alert Threshold Reference

## Node Level

| Metric | Warning | Critical | Duration |
|--------|---------|----------|----------|
| CPU usage | 70% | 85% | 5m |
| Memory usage | 75% | 90% | 5m |
| Disk usage | 80% | 90% | Instant |
| Disk IOPS | - | >5000 | 5m |
| Network packet loss | 0.1% | 1% | 5m |

## Pod Level

| Metric | Warning | Critical | Duration |
|--------|---------|----------|----------|
| CPU usage (based on Limit) | 80% | 95% | 5m |
| Memory usage (based on Limit) | 85% | 95% | 5m |
| Restarts (1h) | 3 | 10 | Instant |
| Container OOMKilled | 1 | 3 | 1h |

## API Server

| Metric | Warning | Critical |
|--------|---------|----------|
| Request latency P99 | 1s | 5s |
| Error rate | 1% | 5% |
| Request rate drop | 50% | 80% |

## ETCD

| Metric | Warning | Critical |
|--------|---------|----------|
| Leader changes (1h) | 2 | 5 |
| DB size | 6GB | 7.5GB (quota) |
| fsync latency P99 | 50ms | 100ms |
