---
name: vineer-prod
description: "Production-ready engineering rules for backend, fullstack, and general code: building features, fixing bugs, refactoring, adding tests, integrating external services, and reviewing changes. Turns vague asks like 'handle errors', 'add retries', 'refactor this', 'add tests', 'fix the bug' into concrete rules: idempotency keys, named invariants, tracer bullets, deep modules, seams for external services, guard clauses, a small blast radius, feature flags, exponential backoff with jitter, golden tests, a single source of truth, and property-based tests. Run `/vineer-prod audit <target>` to review existing code or a diff against the same rules."
argument-hint: "[build | audit | review] [target file, module, endpoint, or diff]"
---

# vineer-prod

Twelve rules for code that survives production rather than code that only passes the demo. Each rule replaces a vague instruction with a concrete one. Apply every rule that fits the change; most changes touch at least four.

## Modes

- `/vineer-prod <task>` or `/vineer-prod build <target>`: build, fix, or refactor following the workflow below.
- `/vineer-prod audit <target>`: read-only review of a file, module, or service. Report violations rule by rule with `file:line`, the failure it causes, and the exact fix. Do not edit unless asked.
- `/vineer-prod review`: the same review, scoped to the current diff (`git diff` plus staged changes).
- No argument: apply the rules to whatever code work is in progress in the conversation.

## Translate vague requests first

When the request is vague, do not guess. Map it to the rule that actually fixes it, and say which rule you applied.

| They say | What they get by default | What to do instead | Rule |
|---|---|---|---|
| "handle errors in the payment endpoint" | a retry charges the card twice | make it idempotent with an idempotency key | 1 |
| "update the order total" | the total drifts away from the items | name the invariant, enforce and assert it after every change | 2 |
| "build the checkout feature" | five half-built layers that don't connect | one thin request from button to database and back first | 3 |
| "refactor this code" | 20 tiny wrappers that each do almost nothing | a deep module: one small public interface, complexity inside | 4 |
| "add tests for checkout" | tests that call the real payment provider | a seam so the payment client can be swapped for a fake | 5 |
| "validate the input" | six levels of nested if statements | guard clauses that return early on invalid input | 6 |
| "fix the billing bug" | 40 files changed, including ones nobody mentioned | keep the blast radius small, only touch the billing module | 7 |
| "replace the old checkout with the new one" | the old one is gone, with no way back | new checkout behind a feature flag, off by default | 8 |
| "retry if the request fails" | instant retries in a loop that hammer the server | exponential backoff with jitter, max 5 attempts | 9 |
| "refactor the report generator" | the output quietly changes | golden tests on the output before refactoring | 10 |
| "add the new prices" | the same price copied into five files that drift apart | one price list everything else reads from | 11 |
| "write tests for the sort function" | three hand-picked examples that pass | property-based tests over thousands of random inputs | 12 |

## Workflow

1. **Scope the change** (rule 7). Before editing, read the code you will change and its callers. Write down the files you expect to touch and why. If the list grows while you work, stop and say why before continuing.
2. **Name the invariants** (rule 2). List the rules that must stay true (money adds up, one active subscription per user, status only moves forward). Put them in your plan; they drive the assertions and tests.
3. **Build the safety net before changing behavior.** Run the existing tests. For refactors, add golden tests first (rule 10). For pure logic, add property tests (rule 12).
4. **Connect the ends first** (rule 3) for new features: one thin working path end to end, then widen it.
5. **Shape the code**: deep modules (rule 4), seams at external boundaries (rule 5), guard clauses at the top (rule 6), each fact in one home (rule 11).
6. **Harden every side effect**: idempotent (rule 1), retried only with backoff and jitter (rule 9), risky replacements behind a flag (rule 8). Apply the production baseline below.
7. **Verify.** Run the project's own test, lint, typecheck, and build scripts and confirm they pass. Read `git diff --stat` and the full diff; every changed line must trace back to the task. Report anything you could not run.

## The rules

### 1. Idempotent: anything that can be retried must be safe to repeat

Doing it twice has the same effect as doing it once. Networks fail, clients time out, users double-click, queues redeliver. Without idempotency a retry charges someone twice.

What must be idempotent: payment and money movement, any `POST` that creates something, webhook handlers, queue and event consumers (delivery is at-least-once), cron and scheduled jobs, data migrations and backfills.

How:

- **Idempotency key for create and charge endpoints.** The client generates one UUID per logical operation (not per attempt) and sends it as an `Idempotency-Key` header. Retries reuse the same key.
- **Store keys server-side** with a uniqueness constraint scoped to the caller, a hash of the request body, a status, and the stored response:

  ```sql
  CREATE TABLE idempotency_keys (
    account_id    bigint      NOT NULL,
    key           text        NOT NULL,
    request_hash  text        NOT NULL,
    status        text        NOT NULL CHECK (status IN ('in_progress', 'done')),
    response_code int,
    response_body jsonb,
    created_at    timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (account_id, key)
  );
  ```

- **Request flow:**
  1. `INSERT ... ON CONFLICT DO NOTHING` the key as `in_progress`.
  2. If the insert did nothing, load the existing row. Different `request_hash`: reject with 422 (same key reused for a different request). Still `in_progress`: return 409 so the client retries later. `done`: return the stored response unchanged.
  3. Perform the side effect, passing the key through to providers that support it (for example Stripe: `stripe.paymentIntents.create(params, { idempotencyKey })`).
  4. Store the response and mark `done`. If the operation fails before any side effect happened, delete the row so a retry can proceed.
  5. Expire keys after a fixed window (24 hours is common).
- **Consumers and webhooks:** dedupe on the event or message ID with a unique constraint before acting.
- **Prefer naturally idempotent writes:** set state instead of incrementing (`UPDATE ... SET status = 'paid' WHERE id = $1 AND status = 'pending'`), upserts (`INSERT ... ON CONFLICT DO UPDATE`), and `PUT` semantics over `POST` where the API allows.

Don't: rely on the frontend disabling the button, check-then-insert without a unique constraint (it races), or increment a balance on every delivery of the same event.

### 2. Invariant: say what must never break, not just what to build

An invariant is a rule that must always be true, no matter what happens. Nobody can guess unwritten rules; name them and they can be protected.

- Write invariants down as sentences in the plan and as comments at the place that enforces them: "order total always equals the sum of item prices", "an account balance never goes negative", "a user has at most one active subscription".
- Enforce at the strongest layer available, in this order:
  1. **Make illegal states unrepresentable** in types (discriminated unions instead of optional fields that must agree; a `PaidOrder` type that cannot lack a `paidAt`).
  2. **Derive instead of store.** A total computed from items cannot drift. Store a derived value only for a measured performance need, and then assert it.
  3. **Database constraints:** `NOT NULL`, `UNIQUE`, `FOREIGN KEY`, `CHECK (quantity > 0)`, partial unique indexes (`UNIQUE (user_id) WHERE status = 'active'`).
  4. **Assertions after every mutation** inside the one module that owns the data.
  5. **Tests**, especially property tests (rule 12), that check the invariant over random sequences of operations.
- Assertions fail loudly: throw, log with context, and surface in error tracking. Never silently "fix" the data and continue.
- Money is integer minor units (cents) or a decimal type, never binary floats.

```ts
function assertInvariant(cond: unknown, message: string): asserts cond {
  if (!cond) throw new Error(`Invariant violated: ${message}`);
}

// inside the Order module, after every change to items:
assertInvariant(
  order.totalCents === order.items.reduce((s, i) => s + i.priceCents * i.qty, 0),
  "order total equals the sum of item prices",
);
```

### 3. Tracer bullet: connect the ends first, then fill in the middle

A tracer bullet is the thinnest version that works end to end, before anything is polished. Building whole layers at once produces layers that rarely fit together.

- First deliverable for any new feature: one request from the UI control (or CLI command, or API call) through routing, validation, the service, and the database, and back to a visible result. Real wiring, minimal logic, hardcoded where that is honest (one product, one currency).
- Cover the tracer with one integration test that exercises the full path.
- Then widen in vertical slices: each slice adds one capability across every layer and keeps the path working.
- Plan tasks as slices ("pay for one item with a saved card"), not layers ("build the payment service", "build the checkout UI").
- The tracer is production code, kept and grown, not a throwaway prototype.

Don't: build the full schema, then the full service layer, then the full API, then discover the UI needs different data.

### 4. Deep module: simple on the outside, powerful on the inside

A deep module has a tiny interface and hides a lot of work behind it. Splitting code into many shallow pieces forces every reader to learn each one.

- Judge a module by functionality divided by interface size. One public function that takes a clear input and handles sequencing, retries, validation, and error mapping internally is deep. A class with ten public methods that must be called in a certain order is shallow.
- Callers should not need to know internal steps, call order, or internal types.
- Merge pass-through layers that only forward arguments (controller to service to repository to client, each a one-line call) unless a layer adds real behavior.
- Do not extract a function or file just to make code shorter. Extract when the piece has a name that hides real complexity, or has a second real caller.
- Defaults over required options. Pull complexity down into the module rather than pushing it up to callers.
- Keep related code together; a feature's logic should not be spread across 15 small files.

Don't: create `utils/formatHelpers/stringWrapper.ts` around a single built-in call, or add an interface with exactly one implementation and no test fake (see rule 5 for when an interface earns its place).

### 5. Seam: leave a socket where you'll want to plug in something else

A seam is a place where one part can be swapped for another without editing the code around it. Without seams, code calls real services directly and cannot be tested safely.

- Put a seam at every boundary with something you do not control or that is slow or nondeterministic: payment providers, email and SMS, third-party APIs, LLM calls, object storage, message queues, the clock, randomness, and UUID generation.
- Define a small interface you own, in your domain's terms, with one production adapter and one fake. Inject it through a constructor or function parameter; wire real adapters in one composition root.
- Prefer fakes (small working in-memory implementations that record calls) over mock libraries that assert on call sequences. Fakes keep tests about behavior.
- Tests never touch real payment or messaging providers. Provider sandboxes are for a separate, opt-in integration suite.
- Seams go at boundaries, not around every class. Internal pure logic needs no interface.

```ts
export interface PaymentGateway {
  charge(input: { customerId: string; amountCents: number; idempotencyKey: string }): Promise<{ chargeId: string }>;
}

export class FakePaymentGateway implements PaymentGateway {
  readonly charges: Array<Parameters<PaymentGateway["charge"]>[0]> = [];
  async charge(input: Parameters<PaymentGateway["charge"]>[0]) {
    this.charges.push(input);
    return { chargeId: `fake_${this.charges.length}` };
  }
}

export function makeCheckout(deps: { payments: PaymentGateway; now: () => Date }) {
  return {
    async pay(/* ... */) {
      /* uses deps.payments and deps.now, never a global client or new Date() */
    },
  };
}
```

### 6. Guard clause: deal with the bad cases first, so the main path stays simple

A guard clause checks for a bad case at the top and exits straight away. Without guards, real logic ends up buried inside deeper and deeper conditions.

- Check preconditions first: missing auth, invalid input, not found, wrong state. Return or throw immediately with a specific error.
- After the guards, the happy path runs at the lowest indentation, top to bottom.
- Keep nesting to two levels or fewer inside a function. Invert conditions and `continue` in loops instead of wrapping the body.
- **Parse at the boundary, don't re-validate everywhere.** Turn untrusted input (HTTP bodies, query strings, env vars, queue messages, files, LLM output) into typed values once, at the edge, with a schema (zod, valibot, pydantic, and so on). Inner code trusts the parsed type.
- Errors name the problem and the field: `400 { "error": "amount_cents must be a positive integer" }`, not `400 Bad Request`.

```ts
async function refund(user: User | null, orderId: string, amountCents: number) {
  if (!user) throw new HttpError(401, "not signed in");
  if (!Number.isInteger(amountCents) || amountCents <= 0) throw new HttpError(400, "amount_cents must be a positive integer");
  const order = await orders.find(orderId);
  if (!order || order.userId !== user.id) throw new HttpError(404, "order not found");
  if (order.status !== "paid") throw new HttpError(409, `cannot refund an order that is ${order.status}`);
  if (amountCents > order.refundableCents) throw new HttpError(422, "amount exceeds refundable balance");

  return payments.refund(order, amountCents);
}
```

### 7. Blast radius: make the change as small as the problem

Blast radius is how much can break if a change goes wrong. Every extra file is extra risk and extra review.

- Touch only what the task needs. No drive-by refactors, renames, reformatting, dependency upgrades, comment rewrites, or "while I was here" improvements in files the task did not require.
- Note unrelated problems you find and report them as follow-ups instead of fixing them in the same change.
- If a fix genuinely needs a refactor, do the refactor as its own step with no behavior change (guarded by golden tests), then make the fix.
- Keep formatting tools scoped to changed lines or files; never reformat the repository as part of a fix.
- Before finishing, read `git diff --stat`. Explain any file that the task description does not obviously require, or revert it.
- Stage and commit only the files for the current change.
- Database changes use expand then contract: add the new column or table, deploy code that writes both, backfill, switch reads, and only then remove the old one in a later change. Never rename or drop in one step on a live system.
- For risky behavior changes, shrink the radius further with a feature flag (rule 8).

### 8. Feature flag: separate shipping code from turning it on

A feature flag ships new code switched off, so it can be turned on later, for some users or all. Without one, a bad change means an emergency rollback.

- Any change that replaces existing user-facing behavior, or that is risky (new payment path, new pricing, new data pipeline), ships behind a flag, **off by default**.
- The old path stays intact and working until the new path has been fully on in production and verified.
- Read flags in one place (a single flags module, per rule 11), never as scattered `process.env` lookups. Evaluate once per request and pass the decision down rather than checking the same flag in ten functions.
- The safe default wins on failure: if the flag service or config is unavailable, behave as if the flag is off.
- Support gradual rollout when the project has more than a handful of users: internal users first, then a percentage bucketed by a stable user ID hash, then everyone.
- Test both paths while the flag exists.
- Flags are temporary. When adding one, record its removal as a follow-up task. After full rollout, delete the flag and the old path together.
- Long-lived kill switches for risky integrations (disable outbound emails, pause a sync job) are fine and should be documented as permanent.

Don't: nest flags inside flags, flip a flag's meaning ("off means new"), or delete the old path in the same change that adds the flag.

### 9. Backoff with jitter: when something is struggling, give it room to recover

Backoff waits longer after each failure. Jitter adds randomness so clients don't all retry at once. Without it, every client retries in the same second and knocks the server down again.

- **Retry only transient failures:** network errors, timeouts, 408, 429, 500, 502, 503, 504. Never retry validation errors, 400, 401, 403, 404, 409, or 422.
- **Retry only idempotent operations** (rule 1). A non-idempotent call is retried only with an idempotency key.
- **Exponential with full jitter:** delay = random between 0 and `min(cap, base * 2^attempt)`. Typical values: base 100 to 500ms, cap 10 to 30s, **max 5 attempts**.
- Honor `Retry-After` headers when present.
- Give the whole operation a deadline, and give every network call a timeout. A retry loop without timeouts can hang forever.
- Retry at one layer only. If the HTTP client, the SDK, and your code each retry 5 times, one failure becomes 125 requests.
- Log each retry with the attempt number, delay, and error, and surface the final failure.
- For a dependency that keeps failing, add a circuit breaker so callers fail fast instead of queueing retries.

```ts
export async function withRetry<T>(
  fn: () => Promise<T>,
  opts: { isRetryable: (err: unknown) => boolean; attempts?: number; baseMs?: number; capMs?: number },
): Promise<T> {
  const { isRetryable, attempts = 5, baseMs = 200, capMs = 20_000 } = opts;
  for (let attempt = 0; ; attempt++) {
    try {
      return await fn();
    } catch (err) {
      if (attempt + 1 >= attempts || !isRetryable(err)) throw err;
      const delayMs = Math.random() * Math.min(capMs, baseMs * 2 ** attempt);
      await new Promise((resolve) => setTimeout(resolve, delayMs));
    }
  }
}
```

Python: use `tenacity` with `stop=stop_after_attempt(5)`, `wait=wait_random_exponential(multiplier=0.2, max=20)`, and a `retry=retry_if_exception(is_retryable)` predicate, rather than hand-writing the loop.

### 10. Golden test: freeze what "correct" looks like before you change anything

A golden test saves known-good output and checks that future output still matches it. Refactors can change behavior in ways nobody notices until a customer does.

- Before refactoring anything with rich output (reports, exports, invoices, emails, serializers, API responses, code generators, renderers, CLI output), capture current output for a representative set of inputs into committed fixture files.
- Choose inputs that cover the edge cases: empty, one item, many items, unicode, negative and zero amounts, rounding boundaries, missing optional fields.
- Normalize nondeterminism before comparing: fixed clock, seeded randomness, stable IDs, sorted keys, stripped timestamps.
- The refactor is done when the golden diff is zero. Any intended output change is a separate, explicit step.
- Updating goldens is a deliberate act (`UPDATE_GOLDEN=1`, `vitest -u`, `--snapshot-update`) and the fixture diff is reviewed like code.
- Store goldens as readable text (JSON with stable formatting, CSV, text) so diffs are meaningful in review.

```python
import os
from pathlib import Path

GOLDEN = Path(__file__).parent / "golden"

def check_golden(name: str, actual: str) -> None:
    path = GOLDEN / name
    if os.environ.get("UPDATE_GOLDEN"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(actual, encoding="utf-8")
        return
    assert actual == path.read_text(encoding="utf-8"), f"{name} differs from golden; rerun with UPDATE_GOLDEN=1 only if the change is intended"
```

In Vitest, `await expect(output).toMatchFileSnapshot("./golden/report.txt")` does the same.

### 11. Single source of truth: one fact, one home

Each fact lives in exactly one place. Copied values drift, and then they disagree.

- Prices, plans, limits, feature lists, enum values, status names, permissions, error codes, and config each have one home. Everything else imports or reads from it.
- Derive types from the schema instead of writing them twice: `z.infer`, pydantic models, ORM-generated types, OpenAPI or GraphQL codegen. Frontend and backend share types through a shared package or generated client, not hand-copied interfaces.
- Load and validate configuration in one module at startup; the app fails fast on missing or malformed env vars. No `process.env.X` scattered through the code.
- Derived values are computed from the source (rule 2), not stored alongside it.
- Before adding a constant, a type, or a config value, grep for it. Reuse the existing one.
- Documentation that restates code (README tables of env vars, API docs) is generated from or checked against the source where practical.
- DRY is about knowledge, not keystrokes: two similar-looking lines that represent different facts are fine to keep separate.

### 12. Property-based test: test the rule, not just the examples

A property-based test checks a rule against thousands of random inputs, not a few hand-picked examples. Happy-path examples pass; the bugs hide in the rest.

Good properties to test:

- **Idempotence:** `sort(sort(xs)) == sort(xs)`, `normalize(normalize(s)) == normalize(s)`.
- **Round trip:** `decode(encode(x)) == x`, `parse(format(d)) == d`.
- **Invariants** (rule 2): the output is sorted and has the same length and elements as the input; a cart total equals the sum of its lines after any sequence of add, remove, and update operations.
- **Oracle:** the optimized function agrees with a simple, obviously correct reference implementation.
- **Algebra:** commutativity, associativity, identity elements (merging configs, combining money amounts).

Libraries: fast-check (TypeScript and JavaScript), Hypothesis (Python), proptest (Rust), rapid (Go), jqwik (Java).

```ts
import fc from "fast-check";

test("sorting twice equals sorting once", () => {
  fc.assert(
    fc.property(fc.array(fc.integer()), (xs) => {
      const once = sortNumbers(xs);
      expect(sortNumbers(once)).toEqual(once);
    }),
  );
});
```

```python
from hypothesis import given, strategies as st

@given(st.lists(st.integers()))
def test_sorting_twice_equals_sorting_once(xs):
    once = sort_numbers(xs)
    assert sort_numbers(once) == once
```

- Keep a few readable example tests for documentation; add properties for coverage.
- When a property finds a failure, the library shrinks it to a minimal input. Add that input as a regular regression test.
- Keep failures reproducible: log the seed and pin it when debugging.

## Production baseline

These apply to every change alongside the twelve rules.

- **Errors:** never swallow an exception. Catch only where you can handle or add context, then rethrow or return a typed error. Users see a safe message; logs get the detail and stack.
- **Timeouts:** every outbound network call, database query, and lock acquisition has an explicit timeout.
- **Security at the boundary:** authenticate, then authorize on the server for every request and every object (check ownership, not just login). Parameterized queries only. Never trust client-sent prices, roles, or user IDs.
- **Secrets:** come from the environment or a secret manager, never source code, logs, error messages, or client bundles.
- **Logging:** structured (key-value or JSON), with a request or correlation ID, at the right level. No secrets, tokens, or full card or personal data in logs.
- **Data access:** list endpoints paginate with a maximum page size. Avoid N+1 queries. Multi-step writes that must succeed together run in one transaction.
- **Concurrency:** assume two requests can hit the same row at once. Use unique constraints, conditional updates, or row locks instead of read-then-write.
- **Observability:** a health check, error tracking for unhandled exceptions, and a metric or log line for each important business event (charge succeeded, charge failed).
- **Tests:** a bug fix starts with a failing test that reproduces it.

## Final checklist

Run through this before reporting the work as done. In audit and review modes, report each failed item with `file:line`, the failure it causes, and the fix.

- [ ] Every retryable side effect is idempotent: keys on create and charge endpoints, deduped consumers, conditional or upsert writes.
- [ ] Invariants are named and enforced by types, derivation, constraints, or assertions, and covered by tests.
- [ ] New features work end to end through a thin path covered by an integration test.
- [ ] Modules have small interfaces; no pass-through layers or one-call wrappers were added.
- [ ] Every external service, the clock, and randomness sit behind a seam; tests use fakes and never hit real providers.
- [ ] Input is parsed once at the boundary; functions open with guard clauses and nest two levels or fewer.
- [ ] `git diff --stat` contains only files the task needs; no drive-by edits; schema changes follow expand then contract.
- [ ] Replacements of existing behavior are behind a flag that is off by default, with the old path intact and a removal task noted.
- [ ] Retries only on transient errors for idempotent operations, with exponential backoff, full jitter, at most 5 attempts, timeouts, at one layer.
- [ ] Refactored output is protected by golden tests with a zero diff.
- [ ] Every fact (price, constant, type, config) has one home; nothing was copied.
- [ ] Pure logic with a clear rule has property-based tests.
- [ ] Production baseline met: no swallowed errors, timeouts set, server-side authorization, no secrets in code or logs.
- [ ] The project's test, lint, typecheck, and build scripts were run and pass; anything that could not run is reported.
