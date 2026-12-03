# Build Guide: Adding a New Conversion

A condensed version of the runbook I wrote so the client team, and a Copilot Studio agent built from this guide, could add new conversions without repeating past failures.

## 1. Questions to answer before building

- [ ] What is the source system, and what does one sample file look like? (Get **2–3 real files**, including a messy one.)
- [ ] Format and delimiter? Are fields quoted? Are there header rows above the real column headers?
- [ ] Where does the posting date come from: file name, a cell, or a field?
- [ ] Which accounts and cost centers does each line map to? Is there a master mapping table?
- [ ] What should happen with an unknown location, code, or blank value? (Answer: **warn, never guess**.)
- [ ] Is there an existing script or spreadsheet that production trusts? (If yes, it's the [parity reference](parity-testing.md).)
- [ ] What control total should the output match, and from which export?
- [ ] How do we test and roll back?

## 2. Build order

1. Write the converter as a pure Python function: `bytes in → (text, warnings) out`.
2. Validate its output with `validate_journal.py` against the sample files.
3. Add it to the Function App as a new `@app.route`. Don't touch existing routes.
4. Deploy from the local project (Flex Consumption editors are read-only).
5. Build the flow with the standard pattern ([flow-pattern.md](../power-automate/flow-pattern.md)).
6. Run all the sample files through the flow end to end.
7. Have the accounting lead import a single file into the ERP test company, then go live.

## 3. Pre-deployment checklist

- [ ] Debits equal credits for every sample file
- [ ] Header control total and line count are correct (statistical accounts handled)
- [ ] LF line endings, tab-delimited, no trailing whitespace
- [ ] Zero unexpected warnings. Every expected warning is documented.
- [ ] No catch-all accounts in the mapping
- [ ] Output file name includes the posting date
- [ ] The flow uses the JSON + base64 body, and Compose steps for content and name

## 4. Using an AI agent with this guide

- Existing SharePoint-triggered flows **can't** be called as agent tools. Only flows built with the **"When an agent calls the flow"** trigger can.
- Agent flows bill against Copilot Studio capacity, so keep the conversions themselves in Azure Functions and use the agent to explain errors and guide builds.
- The guide was trimmed to under 8,000 characters to fit the agent's instruction limit.
