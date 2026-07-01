# analytics-copilot — evaluation report

Execution accuracy over **26** answerable questions (text-to-SQL is judged on whether the result set matches the gold query).

- **Execution accuracy: 0.846** (gate: >= 0.75)
- Valid-SQL rate: 0.846
- Self-corrected (a wrong first draft fixed on retry): 1
- Honestly declined (out of the planner's scope, e.g. window functions / anti-joins): 4
- Cost: $0.00002 per question

**Gate: PASSED**
