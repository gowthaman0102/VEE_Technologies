# Local performance samples

On a 16-logical-CPU Windows workstation with 15.6 GiB RAM, the restored two-tenant fixture ran 96 mixed operations at concurrency four. It recorded zero errors, 12.83 operations per second, median 136.51 ms, p95 1,176.72 ms and p99 1,370.09 ms. Peak sampled RSS was 631.7 MiB with five connections. A separate 40-request run measured 76.41 requests per second with zero errors. Full distributions are in final-production-review.

During local processing the 87-day coverage request took 81 ms, Overview 19 ms and Intelligence 59 ms. The ten Risk pages ranged from 23 to 212 ms. These single-run client measurements include local HTTP overhead. The browser median of per-route median frame intervals was 16.65 ms. Maximum observed layout shift across 32 interaction traces was 0.0312.

The old queue already held 147 jobs when inspected. Worker throughput and provider limits matter. Split workers, limited prefetch, archive page leases, bounded dispatch and lower priority for new historical processing reduce contention. Old tasks retain their original priority. A timed-out queue lease becomes eligible again. No full backlog drain or multi-year load benchmark was completed.
