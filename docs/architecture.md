# Architecture

## Components

| Component | Role |
|---|---|
| **SharePoint Online** | `Inbound` folder where staff drop source exports, and an `Outbound` folder for converted journals. No new tool to learn. |
| **Power Automate (Premium)** | One flow per conversion. Fires on file creation, calls the function, writes the result. The HTTP connector is Premium, so only the accounting lead needs the ~$15/month license. |
| **Azure Functions (Python)** | Stateless HTTP-triggered converters. Deterministic: the same input always produces the same bytes. |
| **ERP on a Linux server** | Imports tab-delimited GL journals and rejects any file that doesn't balance or doesn't match the expected structure. |

## Request / response contract

Every flow sends and receives the same shapes. Holding to that one contract fixed most of the integration bugs in this project.

**Request** (`Content-Type: application/json`):

```json
{
  "fileName": "DailySales_20260716.xml",
  "fileContent": "<base64 of the file bytes>"
}
```

**Response** (`200`):

```json
{
  "output": "<journal text>",
  "outputFileName": "Sales_20260716_journal.txt",
  "warnings": ["Unmapped location 'S99' skipped (2 lines)"]
}
```

- `fileName` is passed through because some sources put the posting date **only in the file name**.
- Warnings are returned, not swallowed. The flow can post them to the accounting lead instead of letting bad data post silently.
- Unparseable input returns `400` with a plain-language message, which Power Automate shows as a failed run. It doesn't hang.

## Function App layout

- Functions use the Python v2 programming model (`@app.route`). A new conversion goes in as a new route, so live functions are never touched.
- Unrelated domains (sales vs. bank deposits, for example) can live in **separate Function Apps** so a deploy to one can't break the other.
- `requirements.txt` lists only what the functions import.

## Deployment (Flex Consumption)

On the Flex Consumption plan, the **portal code editor and the VS Code remote "Files" view are read-only by design**. Every change goes through a local project:

1. Edit the local project in VS Code.
2. Run the tests and the validator against sample files.
3. **Azure Functions: Deploy to Function App.**
4. Test with a known input in the flow and compare the output to the last good result.

One local folder per Function App, so deploying one project never overwrites another.

## Security notes

- Function auth level: **function key**, stored in the flow's HTTP action, not in source control.
- Functions keep no state and write nothing to disk. Files only ever exist in SharePoint (subject to tenant retention) and in transit over HTTPS.
- Outbound folder cleanup: options were evaluated (SharePoint retention policy with a 30-day minimum, a scheduled cleanup flow, or an expiration-date column), and the decision was left to the client.
