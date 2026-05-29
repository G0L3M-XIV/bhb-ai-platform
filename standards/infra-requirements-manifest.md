---
name: infra-requirements.yaml manifest schema
summary: YAML schema that BHB AI product app repos use to declare their infrastructure dependencies — new S3 buckets, additional IAM policy statements, additional Secrets Manager entries, additional ECR repos. bhb-ai-infra reads each app's manifest and implements the declared resources in Terraform.
scope: deploy/infra-requirements.yaml files in bhb-assistant, bhb-agent-assist, and future BHB AI product service repos.
tags: [standard, infra-requirements, manifest, declarative, yaml, terraform-glue, polyrepo]
---

# infra-requirements.yaml manifest schema

Per [ADR-0017](../adrs/0017-infra-repo-separate-from-apps.md), app repos do not import Terraform modules. Instead, each app declares its infrastructure needs in `deploy/infra-requirements.yaml`. `bhb-ai-infra` reads each app's manifest and provisions the declared resources via Terraform modules. The app's "infra surface" is self-documenting in the app repo; the implementation lives once in infra.

## Manifest top-level shape

*A list of `needs`, each typed by `kind` and shaped per kind.*

```yaml
# bhb-assistant/deploy/infra-requirements.yaml
version: 1
app: bhb-assistant
needs:
  - kind: s3-bucket
    name: domain-knowledge-source
    purpose: KB source corpus for the bhb-assistant front-door RAG.
    encryption: aes256
    versioning: enabled
    lifecycle:
      transition_to_glacier_days: 90

  - kind: iam-statement
    purpose: Invoke Claude foundation models on Bedrock for agent code.
    effect: allow
    actions:
      - bedrock:InvokeModel
      - bedrock:InvokeModelWithResponseStream
    resources:
      - arn:aws:bedrock:eu-central-1::foundation-model/anthropic.claude-*

  - kind: secrets-manager-entry
    name: bhb-api-credentials
    purpose: Outbound BHB API token (transport auth, injected at infrastructure boundary).
    description: API token for the BHB backend; rotated quarterly.

  - kind: ecr-repo
    name: bhb-assistant
    immutable_tags: true
    scan_on_push: true
```

## Required top-level fields

*Every manifest declares these.*

- `version` — integer; the manifest schema version (currently `1`).
- `app` — string; the app's name matching the consumer repo (`bhb-assistant`, `bhb-agent-assist`).
- `needs` — list of need declarations.

## Supported need kinds

*The set is small and grows by ADR; not every AWS resource is allowed as a declarable need.*

### `kind: s3-bucket`

*Per-app S3 bucket. Lifecycle, encryption, versioning are declarable.*

Required: `name` (suffix; full name becomes `bhb-ai-<env>-<app>-<name>`), `purpose`.
Optional: `encryption` (`aes256` / `kms`), `versioning` (`enabled` / `disabled`), `lifecycle` (transition rules, expiration), `public_access_block` (defaults to all-blocked).

### `kind: iam-statement`

*Additional IAM policy statement attached to the app's task role.*

Required: `purpose`, `effect` (`allow` / `deny`), `actions`, `resources`.
Optional: `conditions` (IAM condition map).

### `kind: secrets-manager-entry`

*Creates a Secrets Manager entry slot. Values are populated out-of-band (humans / rotation hooks), never in this manifest.*

Required: `name` (suffix), `purpose`, `description`.
Optional: `automatic_rotation` (`{enabled: true, days: 90}` — provisions a rotation Lambda placeholder; the rotation logic is implementation-time work).

### `kind: ecr-repo`

*Container registry for the app's image. Usually one per app per env.*

Required: `name`.
Optional: `immutable_tags` (default `true`), `scan_on_push` (default `true`), `lifecycle` (retain last N images).

### `kind: rds-extension`

*Adds a Postgres extension (e.g., `pgvector`) to the app's RDS instance. The instance itself is provisioned by infra by default; this declares extensions needed.*

Required: `extension` (e.g., `pgvector`, `pg_trgm`).

## Lifecycle: how needs become resources

*App declares; infra implements; manifest is the long-lived contract.*

1. App author adds an entry to `deploy/infra-requirements.yaml` in the same PR as the code change that requires it. The PR description references the new need.
2. The app PR merges. CI does not yet provision the resource.
3. An infra PR in `bhb-ai-infra` reads the updated manifest, instantiates the matching Terraform module, and merges. `terraform plan` is posted in the PR; an SRE-fluent reviewer approves.
4. Infra apply runs. The new resource appears. Its outputs become available via the env-var contract per [`runtime-environment-contract.md`](runtime-environment-contract.md).
5. The app deploy reads the new env var.

Ordering between steps 2 and 4 means there is a window where the app's code references a not-yet-provisioned resource. CI for the app should not block on the resource existing; staging deploy may fail until the infra apply lands. This is intentional — the manifest is the contract that *will* hold, not the contract that holds at every minute.

## Lifecycle: removing a need

*Mark removed; infra destroys after one release cycle.*

- Remove the entry from `infra-requirements.yaml`.
- Add a `removed:` section listing recently-removed needs (with date and reason) — gives infra a clear signal to destroy the resource.
- Infra apply destroys the resource. The `removed:` entry is purged from a subsequent manifest version after the destroy is confirmed.

## What is NOT declarable in this manifest

*Some infra concerns are global to the env and not app-declared.*

- VPC, subnets, NAT, ALB — env-shared infrastructure; lives directly in infra's per-env tfvars.
- ECS cluster — env-shared.
- RDS instance (size, AZs) — env-shared; the app declares extensions only.
- IAM roles themselves — infra creates them; apps declare statements that attach to them.
- Bedrock model access — account-level; not app-scoped.

If an app needs something not in the supported kinds, the path is an ADR that extends the schema — not a manifest workaround.