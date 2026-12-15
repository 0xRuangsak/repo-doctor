# billing-worker

The worker reads `config/production.json`.

Production is created by hand:

1. Open the AWS console and click create for an RDS Postgres instance.
2. Copy the endpoint into `config/production.json`.
3. On a bastion, run `scripts/provision.sh`.
