# Core decision log

The project owner set the release boundary, warehouse example, human-review requirement and safety priorities. Codex implemented these engineering decisions and ran local experiments. No independent person has endorsed them.

## 1. One delivery workflow

The owner chose synthetic pickup and shipment support. Codex kept a single deterministic median comparison and two fictional companies. Live stores, other industries and predictive training require separate grants, labeled data and validation. They would delay testing the handoff. C03 and C05 demonstrate one complete journey. Revisit after an independent operator can reproduce and dispute it.

## 2. Tenant and employee scope

The application engineering owner chose one PostgreSQL schema with forced policies, composite keys and short scoped transactions. Separate databases give stronger physical isolation and increase provisioning work. An application filter alone was too easy to omit. C02 demonstrates two companies with identical public order IDs and different staff rights at one site. Revisit if identity becomes external or multiple sites share a tenant.

## 3. Reviewed knowledge

The engineering reviewer owns publication. Free-form automatic learning would put staff notes into another employee's instructions. Codex restricted the release to a reviewed template, current applicability checks and explicit binding to one edition. This trades flexibility for inspectable safety. C05 and C08 exercise rejection, revocation and a hostile step. Revisit when a reviewer can verify a broader checklist grammar.

## 4. Retention

Operations owns active removal and recovery owns encrypted copies. Codex chose purpose-specific expiration and a separate replay ledger. Unlimited history simplifies debugging but makes reliable withdrawal harder. Private turns expire after 30 simulated minutes and a session change erases them. See C04 and the removal proof in C10. Revisit before processing any different data class.

## 5. Search and generation

The local AI engineer chose exact vector comparison plus lexical search with a deterministic checklist available on failures. An approximate index adds tuning and selective-filter risk for six candidates. Model-generated operations are excluded. C07 showed lexical failure on a paraphrase, and C08 showed that even supported input can produce model abstention. The benchmark governs the measured recommendation. Revisit when a larger independent corpus, broader safety suite and blinded operator feedback are available.

## 6. Release evidence

The release owner requires separately controlled verification in addition to local receipts. Self-reported success cannot establish provenance. Digest matching and exact suite inventories cost setup time and provide explicit refusal reasons in C12. Core remains closed to real data regardless of metadata. Revisit only with separately authorized independent evidence and a new owner request.

## 7. Measured local default

Codex retained the text checklist as the startup path after comparing all four methods. Hybrid search improved observed success by four cases, with a paired 95% interval from zero to 12.5 percentage points. That includes no gain under the frozen rule. Generated wording never improved on the hybrid checklist in these paired decisions. The added CPU work and occasional deterministic fallback make it difficult to justify by accuracy alone. The explicit local RAG profile remains testable. Revisit after a larger family sample and blinded operator trials with a verified-resolution endpoint.

### Error analysis

In development, the model returned an abstention even with both verified counts. The server still showed a safe checklist. The potential harm was inconsistent explanations and avoidable processing. Codex changed the grounding instruction to state the condition for the answer mode, and kept a real-model assertion and output corruption tests in C08. During the first attempted benchmark the validator blocked the word “address” in a general question before a handoff could be offered. C09 tests the distinction between general language and address-like values. Screening patterns cannot guarantee detection of all private material. Core keeps employee prose out of reusable steps.

On the exposed 1.1 replay, all four methods missed one packing-records example. The result was an unnecessary handoff. Hybrid search found the target in the first three on every answerable case, so successful retrieval alone did not guarantee the final action. Codex left the thresholds intact. More paraphrase coverage should be evaluated on a separately frozen set. The owner can decide whether the four observed recoveries justify a broader comparison. No inference about adoption or employee productivity follows.

## 8. Bandit findings and evaluation continuity

The security review removed the wildcard listener, shared test paths and string-built SQL. The [finding register](static.md) records why deterministic fixture order and the restricted recovery operations still require three narrow exceptions. A normal scan checks for new findings. A second scan ignores the exceptions and checks their exact identities. Revisit on any change to these statements, their inputs or the runner. Independent review remains pending.

The SQL change affected two modules included in the original evaluation freeze. Codex retained [version 1.1](../evals/frozen.json) and froze [the security replay](../evals/frozen-1.2.json) before rerunning it. The replay harness reads a versioned copy of the plan. The new freeze also covers the typed queries, database connection code, freeze checker and original digest list. The plan differs only in its evaluation identifier. Cases, labels, rubric, ranking configuration, models and decision rules are unchanged. This exposed rerun checks consistency after maintenance. It supplies no additional independent cases. The in-app C09 card remains a historical snapshot.
