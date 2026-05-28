---
name: ADR 0006 — Identity model: Operator and Scope; no BHB credentials in the system
summary: Identity has two independent axes — Operator (who works with the AI; attribution) and Scope (which customer's data API requests are scoped to; isolation). The system holds no BHB credentials; transport authentication is injected at the infrastructure boundary.
scope: All identity, auth, and audit attribution across BHB AI products.
tags: [adr, identity, operator, scope, credentials, multi-tenant, instance]
---

# ADR 0006 — Identity model: Operator and Scope; no BHB credentials in the system

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*An earlier draft conflated "who works with the AI" with "what tenant is scoped" into a single Actor — which broke for agent-assist (operator is BHB staff, not a customer-user). The BHB identifier model itself is layered: instance_id global, customers_id/users_id per-instance, api_key globally unique.*

The two axes are independent: in bhb-assistant the operator is the customer's own user (same customer as scope); in agent-assist the operator is a BHB support agent acting on behalf of a customer (different namespaces). A single-actor model couldn't represent both.

Separately, BHB API authentication is Basic auth + per-request `api_key` parameter. Holding BHB credentials in the system means storing or forwarding usernames/passwords — a security surface the team prefers to push to infrastructure.

## Decision

*Two-axis identity (Operator + Scope) on every request; system never handles BHB credentials.*

- **Operator** — `{ kind: customer_user | support_agent | service, operator_id, instance_id?, display? }`. The "who" of attribution.
- **Scope** — `{ instance_id, api_key, customers_id? }`. The customer tenant partition; the "whose data" of isolation.
- **`RequestContext { operator, scope }`** replaces the older `UserContext`; no credential fields.
- **No-credentials boundary** — BHB Basic auth is injected by an upstream proxy/mediator; the application supplies only `scope.api_key`.
- **Pairing rule**: per-instance ids (`users_id`, `customers_id`) are never used alone; use `api_key` for the customer (global) and `(instance_id, users_id)` for a customer-user.

## Consequences

*Clean attribution + isolation separation; OAuth migration is a contained change; per-instance ids cannot accidentally be used as global keys.*

- Both axes auditable independently (`operator_*` and `scope_*` on every event).
- agent-assist's "BHB staff operating on a customer's data" case is first-class.
- Future OAuth migration replaces only `AuthMiddleware`; downstream code unaffected.
- BHB credential management is infrastructure's problem, not the application's.

## References

*Related specs, conventions, and prior decisions.*

- ai-base [03-identity](../docs/specs/2026-05-27-ai-base-design/03-identity.md)
- bhb-assistant [01-identity-auth](../docs/specs/2026-05-27-bhb-assistant-design/01-identity-auth.md)
- bhb-agent-assist [01-service-auth](../docs/specs/2026-05-27-agent-assist-design/01-service-auth.md)