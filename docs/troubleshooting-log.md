# Troubleshooting Log

Production issues from the project. Each entry: the symptom, the root cause, the fix, and the rule that came out of it.

## Voids sign

- **Symptom:** The ERP rejected the daily sales journal: debits didn't equal credits.
- **Root cause:** The point-of-sale export reports voids as **positive** numbers that are *already* subtracted from sales. The converter subtracted them again, so the imbalance was exactly **2× the voids**. I traced it to two exact XML lines.
- **Fix:** Voids aren't posted at all. They're informational. After the fix, the file balanced exactly (debits = credits).
- **Rule:** Before writing a sign rule, find out whether a source field is already netted into its totals.

## Silent empty output

- **Symptom:** The business-report function returned an empty file with no error.
- **Root cause:** The input is **comma-delimited with quoted fields**, but the parser was reading it as tab-delimited. Every line parsed as one field and got skipped.
- **Fix:** Use `csv.reader` with the default comma dialect. Fail with a warning when zero lines convert.
- **Rule:** An empty output is an error. Return a warning whenever nothing converts.

## "HTTP request does not contain valid JSON data"

- **Root cause:** The HTTP body was hand-edited JSON, first with an extra nested brace, then with a stray field.
- **Fix:** One canonical body, typed directly into the Body field:
  `{"fileName": "@{triggerOutputs()?['body/{FilenameWithExtension}']}", "fileContent": "@{base64(body('Get_file_content'))}"}`

## Flow hangs at the HTTP step

- **Symptom:** A new deposit flow stayed "running" at the HTTP action instead of failing.
- **Root cause:** The body passed raw file content. Power Automate serialized it as a JSON wrapper (`{"$content-type": ..., "$content": ...}`), not file bytes, so the function got JSON where it expected an .xlsx file, and the flow kept retrying.
- **Fix:** Switch to the JSON + base64 contract and decode with `req.get_json()` + `base64.b64decode()`. The function returns JSON (`output`, plus `depositDate` read from a native Excel date cell).
- **Rule:** Every flow uses the same contract. No exceptions for "just this one file type".

## Sales tax posting to the placeholder account

- **Symptom:** A new county tax jurisdiction posted to the placeholder account, and kept doing so after the mapping had been "fixed".
- **Root cause, part 1:** The new jurisdiction code wasn't in the prefix map, so it fell through to the catch-all.
- **Root cause, part 2:** The edit added `'105  - '` with **two spaces**. `startswith` never matched the real description, and the catch-all hid the failure. I found it by reading the editor's whitespace markers, after diffing input against output showed every other jurisdiction mapped correctly and the totals balanced.
- **Fix:** One character. The reference implementation normalizes whitespace before matching and warns on unmatched codes ([`tax_mapping.py`](../function_app/tax_mapping.py)).
- **Change sequencing:** The client planned to have the source system send real GL codes. The prefix remap has to stay in place until those codes are verified, or *every* tax line would fall to the placeholder.

## "Read-only" production code

- **Symptom:** The function code couldn't be edited in the portal or in VS Code.
- **Root cause:** It's a **Flex Consumption** app. Its portal and remote editors are view-only by design. (A "Sign In" prompt that looked like the cause belonged to a different VS Code extension.)
- **Fix:** Edit the local project, then Deploy to Function App ([architecture.md](architecture.md#deployment-flex-consumption)).

## Power Automate expression gotchas

| Error | Cause | Fix |
|---|---|---|
| Output file contains the literal expression text | File Content entered as text, not an expression | `base64ToBinary(body('HTTP')?['outputFileContent'])` as an expression |
| "Invalid file name" | Complex inline expression in the SharePoint File Name field | Build the name in a **Compose** step first |
| `The template function 'type' is not defined` | Autocomplete inserted `type('Compose')` | Use the **Dynamic content** picker → `outputs('Compose')` |
| "Invalid reference to Compose_2" | Actions renamed after being referenced | Re-select references after renaming |
| Empty file name | `triggerOutputs()?['body/{FileNameNoExtension}']` came back empty | Pass the file name in the request body and let the function build `outputFileName` |

## Azure Portal navigation

The left-menu **Functions** item on some app types only shows keys and proxies. To reach **Code + Test**, go to **Overview → Functions table → (function name)**.
