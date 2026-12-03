# Standard Flow Pattern

Every conversion flow uses the first six actions, in this order. The seventh is a recommended addition that sends warnings to a person.

| # | Action | Configuration |
|---|---|---|
| 1 | **When a file is created in a folder** (SharePoint) | Site + `Inbound/<conversion>` folder |
| 2 | **Get file content** (SharePoint) | File identifier from the trigger |
| 3 | **HTTP** (Premium) | `POST` to the function URL with the function key, `Content-Type: application/json`, body below |
| 4 | **Compose: content** | `body('HTTP')?['output']` |
| 5 | **Compose: file name** | `body('HTTP')?['outputFileName']` |
| 6 | **Create file** (SharePoint) | Folder `Outbound/<conversion>`, Name = output of step 5, Content = output of step 4 |
| 7 | **Condition: warnings** *(recommended addition)* | If `length(body('HTTP')?['warnings'])` > 0, email the accounting lead |

## HTTP body

Type this directly into the Body field. Don't build it in the expression editor.

```json
{
  "fileName": "@{triggerOutputs()?['body/{FilenameWithExtension}']}",
  "fileContent": "@{base64(body('Get_file_content'))}"
}
```

## Rules

- **Compose first.** Never put complex expressions straight into the SharePoint File Name or File Content fields.
- **Pick references from the Dynamic content picker.** Autocomplete can insert the wrong function (`type()` instead of `outputs()`).
- **Re-select references after renaming an action.** Renamed actions break existing references.
- If a converter returns binary output, decode it with `base64ToBinary(...)` **as an expression**.
