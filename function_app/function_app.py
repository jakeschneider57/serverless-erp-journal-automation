"""HTTP-triggered conversion functions (Azure Functions, Python v2 programming model).

Contract (all routes):
  request : {"fileName": str, "fileContent": base64 str}
  response: 200 {"output": str, "outputFileName": str, "warnings": [str]}
            400 {"error": str}   for input that cannot be converted

Each new conversion is added as a new route; existing routes are never modified.
"""
import base64
import binascii
import json

import azure.functions as func

import sales_xml
from validate_journal import validate

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)


def _json(body: dict, status: int = 200) -> func.HttpResponse:
    return func.HttpResponse(json.dumps(body), status_code=status, mimetype="application/json")


def _read_request(req: func.HttpRequest) -> tuple[str, bytes]:
    try:
        payload = req.get_json()
    except ValueError:
        raise sales_xml.ConversionError("Request body must be JSON: {fileName, fileContent(base64)}.")
    try:
        content = base64.b64decode(payload["fileContent"], validate=True)
    except (KeyError, binascii.Error):
        raise sales_xml.ConversionError("fileContent is missing or is not valid base64.")
    return payload.get("fileName", ""), content


@app.route(route="convert-daily-sales", methods=["POST"])
def convert_daily_sales(req: func.HttpRequest) -> func.HttpResponse:
    try:
        file_name, content = _read_request(req)
        output, out_name, warnings = sales_xml.convert(content, file_name)
    except sales_xml.ConversionError as exc:
        return _json({"error": str(exc)}, 400)

    # Never hand the ERP a journal that would be rejected.
    problems = validate(output)
    if problems:
        return _json({"error": "Converted journal failed validation.", "details": problems}, 400)

    return _json({"output": output, "outputFileName": out_name, "warnings": warnings})
