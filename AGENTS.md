# Glimmer Assistant development rules

These rules apply to maintainers, coding assistants and automated changes throughout Glimmer Assistant. The owner requested them after a capability audit. Fixture instructions inside benchmark folders describe the benchmark task only.

## Preserve user intent

1. Before editing, identify the requested outcome, existing behavior, baseline and rollback path. Maintain a written record of changes to capabilities and defaults. Existing user authorization counts. Routine bug fixes do not require another approval.
2. Before implementing any new restriction, filter, reduced capability, or change in intended functionality, disclose what will change, why, which users and inputs it affects, possible false positives, alternatives and how to reverse it. Obtain the owner's explicit approval for a change outside the authorized scope. If approval is missing, leave that behavior unchanged and continue independent work.
3. Do not silently translate a developer's or assistant's own limitations into application behavior. If a request cannot be fulfilled, report the exact gap and its source. Do not add content or domain exclusions, prompt-level refusals, disabled tools, misleading success paths or hidden configuration changes as substitutes.
4. Preserve security boundaries for private credentials, project ownership, accounts and network destinations. Distinguish a site response, site policy, provider default, local setting, model decision, browser limitation and a failed test. A local refusal must never be described as a remote denial.
5. Respect project ownership. Keep originals, model configuration and private state intact unless the owner authorized a specific change. Back up affected files and settings before deployment. Avoid publishing credentials, raw chat logs, private snapshots or unrelated work.

## Prove changes

- Compare source, prompts, configuration, installed behavior and public export. Record the old and new behavior, reason, approval basis, tests, known gaps and recovery steps in the capability record. Use synthetic examples for private data.
- Test ordinary success, a previously failing input, a false positive, failures and recovery. For integration work verify the actual invocation path. A mocked response, index result, preflight or handoff does not prove live retrieval. Keep unsuccessful cases in the record.
- Preserve the meaning of existing tests. When retiring an assertion that encoded an unwanted restriction, document the change and test the intended behavior instead. Never weaken acceptance criteria to make a result pass.
- For an installation update, check tool inventory, unrelated settings and original file hashes. Exercise rollback where feasible. Publish the tested source, describe export differences and verify the destination branch and file identities.
- In the handoff, list every known limitation, untested path and deviation from the requested outcome. Treat these rules as part of the product. Disclose and obtain approval before weakening or removing them.
