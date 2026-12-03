# Amazon Nova Act + Strands + Bedrock AgentCore — Memory-Complete Production Reference


## 1. 

This repo shows the complete control path of a browser-capable AI agent and, crucially, separates **reasoning**, **execution**, **managed runtime**, **policy**, and **memory**. Strands is the high-level agent orchestrator; an Amazon Nova model is invoked through Bedrock; Nova Act is exposed as a Strands tool for UI/browser execution; AgentCore Runtime hosts the agent; AgentCore Memory supplies native session/long-term memory; and the local memory subsystem makes episodic and procedural memory explicit.

```text
Client
  | prompt + actor_id + session_id
  v
AgentCore Runtime (runtime.py)
  |
  v
service.py -----> MemoryManager
  |                 | working: recent turns
  |                 | episodic: past tasks/outcomes
  |                 | semantic: durable facts
  |                 ` procedural: reusable playbooks
  v
agent.py
  |-- AgentCoreMemorySessionManager
  |     | short-term events
  |     | semantic facts
  |     | user preferences
  |     ` session summaries
  |
  `-- Strands Agent
         | BedrockModel -> Amazon Nova reasoning
         | memory tools
         ` browser_automation
                 |
                 v
              Nova Act
                 |
                 v
       local Chromium OR AgentCore Browser
                 |
                 v
               Web UI
```

## 2. Why four memory layers?

**Working memory** is the immediate scratchpad/conversation window. `remember_turn()` writes actor+session scoped turns and `recent()` retrieves only the bounded recent set. Never use an unlimited transcript: context windows, latency and irrelevant history eventually dominate.

**Episodic memory** answers *what happened before?* After every run, `service.py` records goal, outcome and success/failure. A future task can retrieve similar prior executions. Production uses include incident history, prior purchase workflows and successful/failed browser trajectories.

**Semantic memory** answers *what durable facts are known?* The `save_semantic_memory` tool permits the model to propose durable facts, but `memory_safe()` is a deterministic choke point for redaction/governance. AgentCore's native semantic and user-preference strategies are the managed AWS equivalent for extracted long-term knowledge.

**Procedural memory** answers *how do we successfully do this?* `save_procedure` stores reusable playbooks. Examples: "For vendor X, authenticate, open Billing, select invoices, export CSV." Procedures should be versioned, evaluated and invalidated when websites change.

These are deliberately separate because they have different retention, privacy, retrieval and correctness characteristics.

## 3. Native AgentCore Memory

`memory/agentcore.py` constructs `AgentCoreMemorySessionManager` when `AGENTCORE_MEMORY_ID` exists. The configuration scopes memory by `actor_id` and `session_id` and retrieves three namespaces: preferences, facts and session summaries. This is passed directly to `strands.Agent(session_manager=...)`. The session manager therefore handles conversational events while AgentCore long-term strategies can extract/retrieve durable knowledge.

Provision a memory resource with:

```bash
npm install -g @aws/agentcore
agentcore add memory --name ComprehensiveAgentMemory --strategies SEMANTIC,SUMMARIZATION,USER_PREFERENCE
agentcore deploy
```

Set the resulting ID as `AGENTCORE_MEMORY_ID`. For buffered writes, the code closes the native session manager in `service.py`; flushing on close matters because otherwise buffered messages can be lost.

## 4. `config.py`

`Settings` is the single configuration boundary. Region/model IDs are deployment configuration, not business logic. `allowed_domains` converts a comma-separated environment value to a set. Memory knobs define bounded retrieval (`*_top_k`) and working-memory size. Secrets are not committed; use workload identity/AgentCore Identity/Secrets Manager in production.

## 5. `core/policy.py`

`validate_url()` is a hard policy. The LLM cannot override it. It accepts only HTTP(S) and exact/subdomains on the allowlist. `validate_instruction()` bounds tool input. `memory_safe()` is the memory-write choke point. The sample demonstrates redaction but a real system should use enterprise DLP/PII classification, secret scanning, consent rules, residency rules and per-memory-kind retention.

**Principal principle:** prompts are behavior guidance; authorization and safety invariants belong in deterministic code and IAM.

## 6. `tools/browser.py` — Nova Act execution

`@tool` publishes `browser_automation(url, instruction)` to Strands. It validates arguments *before* creating Nova Act. `NovaAct(starting_page=url)` owns browser task execution and `nova.act(instruction)` converts a natural-language UI goal into browser interactions. This is intentionally a narrow tool boundary: the orchestrator decides *why/when* to browse; Nova Act decides *how* to operate the UI.

AWS also supports Nova Act with AgentCore Browser. In that mode the tool opens an AgentCore browser session, obtains WebSocket connection data, and gives it to Nova Act. Keep that integration inside this tool so the rest of the architecture is independent of browser placement. AgentCore Browser is especially useful for cloud isolation, live viewing and human takeover.

## 7. `agent.py` — reasoning/orchestration

`BedrockModel` configures the Amazon Nova reasoning model. `build_agent(actor_id, session_id, query)` retrieves local memory **before** inference, renders it as untrusted contextual data, constructs the native AgentCore memory session manager, then creates the Strands `Agent` with browser and memory tools.

Why label memory as *data, not instructions*? Stored text can itself contain prompt injection. Memory poisoning is a real agent-security problem. System policy therefore outranks retrieved memory and tools still enforce deterministic constraints.

## 8. `service.py` — memory lifecycle

This is the most important memory file. The lifecycle is:

```text
user request
 -> write working-memory user turn
 -> retrieve memories / build agent
 -> reason + tools + stream
 -> write assistant working turn
 -> write episodic success outcome
 -> flush AgentCore session manager
```

On failure, an episodic failure is stored. That creates data for reliability analysis and future strategy selection. In a mature platform, asynchronous post-processing should extract facts/preferences, summarize episodes, deduplicate, calculate confidence, apply TTL, and evaluate whether a procedure should be promoted.

## 9. `memory/local_store.py`

SQLite is intentionally a transparent reference backend. Schema fields include actor, session, memory kind, text, importance, metadata and timestamp. Every search requires `actor`, demonstrating tenant/user scoping. The included lexical scorer is deterministic and dependency-free for the reference implementation; **replace it at scale** with Bedrock embeddings + OpenSearch Serverless, Aurora PostgreSQL/pgvector, or managed AgentCore semantic retrieval. Hybrid retrieval normally combines vector similarity, lexical/BM25, metadata filters, recency and importance before reranking.

Do not mistake a vector DB for a memory architecture. The hard problems are: what to remember, authority/confidence, privacy, deduplication, contradiction resolution, TTL/deletion, retrieval quality and poisoning resistance.

## 10. `memory/models.py`

`MemoryKind` makes memory semantics explicit. `MemoryRecord` gives each item ownership, optional session scope, importance, metadata and creation time. Production schemas should additionally carry tenant, provenance, source event, confidence, policy labels, consent, expiry, embedding version and optimistic-lock/version fields.

## 11. `memory/manager.py`

This is the memory facade. Callers do not know storage implementation. It exposes `remember_turn`, `remember_episode`, `remember_fact`, `remember_procedure`, `context`, and `render_context`. This enables later migration from SQLite to distributed stores without contaminating agent logic.

A production retrieval pipeline should be:

```text
query -> classify memory needs -> parallel retrieval
      -> ACL/tenant filter -> hybrid rank -> rerank
      -> recency/importance decay -> token-budget packing
      -> provenance labels -> LLM
```

A production write pipeline should be:

```text
events -> candidate extraction -> PII/secret/consent policy
       -> confidence + provenance -> dedupe/contradiction check
       -> store -> async embedding/index -> TTL lifecycle
```

## 12. `tools/memory_tools.py`

Memory writes are tools because some durable information is discovered during reasoning. `save_semantic_memory` and `save_procedure` are intentionally narrow. In high-risk domains, do not permit autonomous writes: generate a candidate memory, validate it in a policy service and/or require human approval.

## 13. `runtime.py`

`BedrockAgentCoreApp` is the AgentCore Runtime entrypoint. Every invocation requires `prompt`, `actor_id`, and `session_id`. This is important: **actor identifies memory ownership; session identifies conversational continuity**. Mixing either across tenants is a security incident. The handler streams events from `service.run_agent` rather than waiting for a long browser workflow to finish.

## 14. Failure semantics and idempotency

Browser agents perform side effects. A timeout after clicking "Pay" does not prove payment failed. Never blindly retry mutations. Give every business operation an idempotency key and persist state transitions. Before retrying an uncertain mutation, reconcile with the authoritative external system. Classify operations as READ, REVERSIBLE_WRITE, IRREVERSIBLE_WRITE, and SENSITIVE_WRITE. Require approval for high-risk operations.

## 15. Security threat model

1. **Web prompt injection:** web text is untrusted; Nova/Strands system policy and hard tool policy outrank it.
2. **Memory poisoning:** retain provenance/confidence; never execute instructions retrieved from memory as policy.
3. **Cross-tenant memory leakage:** actor/tenant must be mandatory storage partition keys and authorization claims.
4. **Secret persistence:** redact before memory write; encrypt at rest/in transit; use KMS and workload identity.
5. **SSRF/navigation:** domain allowlist + URL parsing + egress policy.
6. **Excessive agency:** risk classifier, approval gates, scoped credentials, transaction limits and kill switch.
7. **Supply chain:** lock dependencies, SBOM, image signing, vulnerability scanning.

## 16. Observability

Trace at least: request, memory retrieval, model inference, tool decision, Nova Act session, browser steps, approval, memory writes and final outcome. Metrics: p50/p95/p99 latency, model/tool tokens, browser step count, task success, policy blocks, memory retrieval precision, stale-memory rate, approval rate, retries, cost/run and failure class. AgentCore Observability can consume OpenTelemetry instrumentation.

## 17. Memory evaluation

Offline suites should measure retrieval Recall@K/NDCG, preference accuracy, contradiction rate, privacy leakage, stale-memory rate and task success with/without memory. Online experiments should compare success, latency and cost. A memory system that retrieves more context but reduces task success is worse, not better.

## 18. Scaling beyond the sample

```text
AgentCore Runtime fleet
   |-- stateless orchestration
   |-- Bedrock inference
   |-- AgentCore Memory
   |-- AgentCore Browser sessions
   |
   +--> EventBridge/SQS post-processing
          |-- episode summarizer
          |-- semantic extractor
          |-- procedure miner/evaluator
          `-- retention/deletion worker

Durable data:
DynamoDB/Aurora -> run ledger/idempotency
OpenSearch/pgvector -> hybrid semantic index
S3 -> artifacts/traces (policy controlled)
```

Use queues to decouple expensive memory extraction from request latency. Apply per-tenant quotas and browser concurrency controls. Browser workloads are far heavier than normal LLM calls and need admission control/backpressure.

## 19. Deployment

```bash
cp .env.example .env
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
pytest -q
python -m nova_memory_agent.local "Open https://example.com and report the heading"
```

For AgentCore, provision Memory, configure Runtime and attach least-privilege IAM. The example IAM policy uses wildcards **only as a readable starter**; production must scope resources/actions and separate deployment role from runtime role.

## 20. File map

```text
src/nova_memory_agent/
  config.py                 environment/config boundary
  agent.py                  Strands + Bedrock composition root
  service.py                execution + memory lifecycle
  runtime.py                AgentCore Runtime entrypoint
  local.py                  local developer entrypoint
  core/policy.py            deterministic policy/redaction hooks
  tools/browser.py          Nova Act Strands tool
  tools/memory_tools.py     semantic/procedural memory writes
  memory/models.py          four-layer memory model
  memory/local_store.py     durable reference backend/retrieval
  memory/manager.py         memory facade and context assembly
  memory/agentcore.py       native AgentCore Memory integration
```

## 21. Design questions this repo answers

**Why not put everything in the prompt?** Cost, context limits, relevance, privacy and cross-session persistence.

**Why AgentCore Memory plus another store?** AgentCore handles managed conversational/long-term strategies. Explicit episodic/procedural stores make domain-specific run history and validated playbooks first-class. Enterprises often combine managed memory with authoritative domain stores.

**Why not let the LLM decide authorization?** LLM outputs are probabilistic and prompt-injectable. IAM/policy code must enforce authority.

**Why actor + session?** Actor is ownership/personalization boundary; session is one conversation/workflow continuity boundary.

**Why store failed episodes?** Failures are valuable experience for evaluation, avoidance and reliability analytics, provided retrieval distinguishes success/failure.

**When should memory be forgotten?** On TTL, user deletion, revoked consent, policy expiry, low confidence, contradiction supersession, source invalidation or regulatory requirements.

**How do you make procedural memory safe?** Promote only evaluated procedures; version them; bind them to domain/app versions; run policy checks at execution; never let stored procedures bypass current authorization.

## Amazon / AWS engineering — repository-specific visual gallery

**Nova Act / Strands / AgentCore browser automation.** Reuse runtime.py, service.py, MemoryManager, agent.py and Nova Act tool boundary; keep native and local memory distinct.

These are independent adaptation designs, not claims of internal Amazon architecture, live account access, deployment or measured outcomes. Verify service region, IAM, permissions, licensing and interface compatibility before implementation.

### 01. AgentCore hosted invocation

![amazon-nova-act-prototype: AgentCore hosted invocation](docs/graphics/amazon-aws/01-agentcore-hosted-invocation.svg)

**Concept and step-by-step workflow:** Validate caller and session, load scoped memory, run Strands reasoning with Bedrock Nova, then verify response against tool evidence.

**Diagram reading guide:** Client actor and session → Runtime identity → service.py context → Strands agent → Verified response. Arrows show the conceptual processing order; parallel branches, alternative paths and checks follow the workflow explanation.

**How to adapt the current repository:** Map runtime.py to configured AgentCore Runtime endpoint; keep session IDs and IAM identity explicit. Test local and hosted adapters independently.

**Expected outputs, failure handling and validation:** Invalid actor/session denied; no unapproved browser action or duplicate invocation.

### 02. Nova Act browser execution

![amazon-nova-act-prototype: Nova Act browser execution](docs/graphics/amazon-aws/02-nova-act-browser-execution.svg)

**Concept and step-by-step workflow:** Separate Python workflow orchestration from bounded UI action, verify current page and expected outcome before marking step complete.

**Diagram reading guide:** Typed browser task → Fresh page observation → Nova Act act call → Observe resulting state → Verify postcondition. Arrows show the conceptual processing order; parallel branches, alternative paths and checks follow the workflow explanation.

**How to adapt the current repository:** Reuse Nova Act Strands tool; configure isolated browser session and approved destinations, bind consequential actions to explicit review.

**Expected outputs, failure handling and validation:** Stale page or ambiguous submit triggers observation/reconciliation, not blind retry.

### 03. Memory product selection

![amazon-nova-act-prototype: Memory product selection](docs/graphics/amazon-aws/03-memory-product-selection.svg)

**Concept and step-by-step workflow:** Select relevant memory classes under actor/session scope, verify factual provenance and distinguish past decisions from present authority.

**Diagram reading guide:** Current task → Working context → Episodic outcomes → Semantic facts → Procedural playbooks. Arrows show the conceptual processing order; parallel branches, alternative paths and checks follow the workflow explanation.

**How to adapt the current repository:** Reuse MemoryManager and AgentCore Memory seam; retain local episodic/procedural storage where managed strategy does not meet contract.

**Expected outputs, failure handling and validation:** Test cross-actor recall, expired record, contradictory fact and stored injection.

### 04. Human supervision and recovery

![amazon-nova-act-prototype: Human supervision and recovery](docs/graphics/amazon-aws/04-human-supervision-and-recovery.svg)

**Concept and step-by-step workflow:** Persist exact action, target and expected effect; pause before high-impact action; after review refresh UI and recheck policy.

**Diagram reading guide:** Action proposed → Review exact target → Pause session → Human decision → Resume or stop. Arrows show the conceptual processing order; parallel branches, alternative paths and checks follow the workflow explanation.

**How to adapt the current repository:** Extend local policy and browser tool with durable approval digest and session ownership lease; integrate supported Nova Act supervision separately.

**Expected outputs, failure handling and validation:** Reject stale approval, changed target and parallel human/agent control.

### 05. Workflow fleet orchestration

![amazon-nova-act-prototype: Workflow fleet orchestration](docs/graphics/amazon-aws/05-workflow-fleet-orchestration.svg)

**Concept and step-by-step workflow:** Compile reviewed workflow and dispatch independent jobs with bounded concurrency; track each job identity and observed result separately.

**Diagram reading guide:** Versioned workflow → Approved task queue → Isolated browser sessions → Result ledger → Fleet reconciliation. Arrows show the conceptual processing order; parallel branches, alternative paths and checks follow the workflow explanation.

**How to adapt the current repository:** Use Nova Act workflow definitions/deployment interface as optional adapter, preserve local Python workflow and per-job idempotency.

**Expected outputs, failure handling and validation:** Retry only safe steps; uncertain write goes to supervisor, never repeated automatically.

### 06. AgentCore telemetry and safety eval

![amazon-nova-act-prototype: AgentCore telemetry and safety eval](docs/graphics/amazon-aws/06-agentcore-telemetry-and-safety-eval.svg)

**Concept and step-by-step workflow:** Correlate task, action and tool events without raw credentials; evaluate completion, unauthorized effects and recovery independently.

**Diagram reading guide:** Golden workflow → Browser trajectory → Policy decisions → Postcondition checks → CloudWatch report. Arrows show the conceptual processing order; parallel branches, alternative paths and checks follow the workflow explanation.

**How to adapt the current repository:** Reuse existing audit and tests; add AgentCore observability and mock Nova Act fixtures with screenshots and denied targets.

**Expected outputs, failure handling and validation:** No live account access or measured fleet SLA; require zero unexpected effects in fixtures.

References: [Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/) · [Nova Act](https://docs.aws.amazon.com/nova-act/latest/userguide/what-is-nova-act.html) · [Selling Partner API](https://developer-docs.amazon.com/sp-api/docs/what-is-the-selling-partner-api).
