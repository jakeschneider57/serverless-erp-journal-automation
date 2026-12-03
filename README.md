# Serverless ERP Journal Automation

**Drop a file into SharePoint and get an ERP-ready accounting journal back, with no scripts run by hand.**

I designed and built this automation platform at my managed service provider for a multi-location retail and route-service company. Their accounting team posts daily sales, bank deposits, AR payments, and business reports into an ERP that runs on a **Linux server**. Each source system exports its own format: XML, Excel, and quoted CSV. The ERP only accepts one strict, tab-delimited, balanced journal format.

Before this project, the client's accounting lead converted each file by hand. She ran a Python script against one file at a time from a local drive, then carried the result over to the ERP server. The goal was simple: **drop a file in a SharePoint folder and get the converted file back**. It had to be deterministic, auditable, and cheap.

This repository is a **portfolio write-up with a working reference implementation**. Account numbers, location codes, and sample data are fictional. Client names, vendor systems, and the production code are not included.

---

## Architecture

```mermaid
flowchart LR
    U[Accounting staff] -- drop export --> IN[(SharePoint<br/>Inbound folder)]
    IN -- file created trigger --> PA[Power Automate<br/>Premium HTTP]
    PA -- "POST JSON {fileName, fileContent: base64}" --> AF[Azure Functions<br/>Python, Flex Consumption]
    AF -- "{output, outputFileName, warnings}" --> PA
    PA -- create file --> OUT[(SharePoint<br/>Outbound folder)]
    OUT -- journal file --> ERP[ERP on Linux server<br/>GL journal import]
```

Each conversion is one Power Automate flow plus one HTTP-triggered Python function. All conversions share the same seven-step flow pattern and the same JSON contract ([docs/architecture.md](docs/architecture.md)):

```
SharePoint "file created" → Get file content → HTTP POST (JSON + base64)
  → Azure Function → Compose (content) → Compose (file name) → Create file in Outbound
```

## Conversions built on the platform

| Source export | Format | Output |
|---|---|---|
| Point-of-sale daily sales (dozens of stores and delivery routes) | XML, date only in the file name | Sales journal |
| Payment-processor AR export | .xlsx with report header rows above the real column headers | AR cash journal |
| Route business report | Quoted, comma-delimited CSV (16 columns) | Sales and sales-tax journal |
| Daily bank deposit workbook | .xlsx, deposit date in a cell | Bank journal |

## Why Azure Functions instead of an AI agent

The client asked whether a Copilot agent should do the conversions itself. I priced both options:

| Option | Cost | Behavior |
|---|---|---|
| Copilot Code Interpreter for every file | ~$0.17 per file, about $17–85/month at 100–500 files | Non-deterministic. Accounting output could vary from run to run. |
| **Azure Functions running the conversion code** | Fits in the Functions free tier. Only cost is one Power Automate Premium license (~$15/month). | Same input always gives the same output |

I recommended deterministic functions for the conversions and **kept AI for explaining errors to users**. I also wrote a build guide so a Copilot Studio agent could help staff build and maintain new conversions ([docs/build-guide.md](docs/build-guide.md)).

## Engineering highlights

**Byte-for-byte parity with the legacy production converter** ([docs/parity-testing.md](docs/parity-testing.md))
The Python conversion had drifted from the legacy Perl converter the ERP team actually trusted. Only 12 of ~30 locations were mapped, catch-all accounts were silently absorbing unmapped data, and some line combinations were wrong. I ran the Perl script in a sandbox to produce ground-truth output, ported it rule for rule, and diffed the two until the **MD5 hashes matched** (421 lines, 0 warnings). The response contract with Power Automate didn't change.

**Finding a journal that wouldn't balance** ([docs/troubleshooting-log.md](docs/troubleshooting-log.md#voids-sign))
The ERP rejected journals as out of balance. The gap was exactly **2× the voided sales**: voids are exported as positive numbers that are *already* subtracted from sales, and the converter subtracted them a second time. I traced the gap to two specific XML lines, then built a reusable validator ([`validate_journal.py`](function_app/validate_journal.py)). It checks field structure, debit/credit balance, header control totals, line endings, and keeps statistical piece-count accounts out of the money totals.

**No silent failures**
I removed every catch-all "suspense" account and default center. Unmapped locations or tax codes now produce explicit warnings returned to the flow, instead of quietly posting to the wrong place.

**Diagnosing a one-character production bug**
County sales tax kept posting to a placeholder account even after the fix had been "made." The edit had a **double space** in a description prefix, so the match failed silently and fell through to the catch-all. I found it by diffing the input against the output, one jurisdiction at a time. The [reference implementation](function_app/tax_mapping.py) now normalizes whitespace before matching.

**A JSON + base64 contract that stopped the hanging**
One flow hung at the HTTP step instead of failing. When raw file content is sent, Power Automate wraps it as JSON (`{$content-type, $content}`) rather than sending file bytes, and then keeps retrying. I standardized every flow on `{"fileName": ..., "fileContent": base64(...)}` in and `{"output": ..., "outputFileName": ..., "warnings": [...]}` out.

## Repository layout

```
function_app/
  function_app.py        HTTP-triggered Azure Functions (Python v2 programming model)
  journal.py             journal line model, Decimal money, file rendering
  sales_xml.py           POS daily-sales XML → journal (voids handled correctly)
  tax_mapping.py         sales-tax GL mapping with whitespace-safe prefix matching
  mappings.py            fictional location / account tables
  validate_journal.py    balance, control-total, structure, line-ending validator (also a CLI)
  host.json, requirements.txt
power-automate/
  flow-pattern.md        exact flow configuration and expressions
docs/
  architecture.md        components, contract, deployment (Flex Consumption)
  parity-testing.md      legacy → diff → MD5 method
  troubleshooting-log.md case studies from production
  build-guide.md         runbook for building new conversions
sample_data/             fictional input files
tests/                   unittest suite (no Azure dependencies needed)
```

Run the tests (Python 3.10+):

```bash
python -m unittest discover -s tests -v
```

Validate a journal file from the command line:

```bash
python function_app/validate_journal.py path/to/journal.txt
```

## Tech stack

Azure Functions (Python v2 model, Flex Consumption) · Power Automate (Premium HTTP connector, expressions) · SharePoint Online · Copilot Studio · Python (`decimal`, `xml.etree`, `csv`, `openpyxl`, `pandas`) · VS Code Azure Functions extension · Perl (reading and porting legacy code) · bash (`diff`, `md5sum`) · ERP GL journal import on a Linux server

## About

Built by **Jacob Schneider**, Tier 3 Engineer at an MSP. B.S. in Cybersecurity Analytics and Operations (Penn State), CompTIA Security+.
[LinkedIn](https://www.linkedin.com/in/jake-schneider57/) · [More projects](https://github.com/jakeschneider57)
