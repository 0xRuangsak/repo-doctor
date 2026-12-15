# Performance, observability, and operations

Read this for a service that is being prepared for production, or when you can see a concrete bottleneck or an operational gap in the files. Do not add a metrics vendor, a cache cluster, or a load test against a live system by default.

## Performance

Look for work that scales with the whole table on a user request, unbounded loops, and N+1 queries you can see in the code. Fix the one you can measure or demonstrate with a test. A hunch about "it might be slow" is a note, not a refactor.

Do not add a cache until the code shows a repeated expensive read and the project already has a place to put one. Invalidation is part of the change, or you do not add the cache.

## Observability

A long-running service should have a health check that fails when the process cannot serve, and logs that include a request id without including secrets, tokens, or full payment data. Use the logging library already in the repo.

Do not add a new tracing vendor. If no service exists, do not add one so that there is something to observe.

## Operational readiness

When the repo deploys a stateful system, the docs need a rollback note and a backup owner. Write the note. Do not create the backup in a cloud account.

Timeouts and retries belong on calls that can hang. A retry must be idempotent or it must not retry a write. If you cannot tell, do not add the retry; record the risk.

## Verify

A unit test for a timeout or a health failure you added. A load test is `not-run` unless the user asked and the target is a local fixture. Never point a load test at production.
