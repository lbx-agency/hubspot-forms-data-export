"""Export all HubSpot forms and their fields to CSV.

Usage:
    uv run export_hubspot_forms.py

Requires a HUBSPOT_SERVICE_KEY environment variable (see .env.example).
"""

import csv
import json
import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

API_BASE_URL = "https://api.hubapi.com"
FORMS_ENDPOINT = f"{API_BASE_URL}/marketing/v3/forms"
PAGE_LIMIT = 100
MAX_RETRIES = 5

OUTPUT_DIR = Path(__file__).parent / "exports"
FORMS_CSV_PATH = OUTPUT_DIR / "forms.csv"
FIELDS_CSV_PATH = OUTPUT_DIR / "form_fields.csv"

FORMS_CSV_FIELDS = [
    "form_id",
    "name",
    "form_type",
    "created_at",
    "updated_at",
    "archived",
    "field_group_count",
    "field_count",
]

FIELDS_CSV_FIELDS = [
    "form_id",
    "form_name",
    "group_index",
    "group_type",
    "field_name",
    "field_label",
    "field_type",
    "required",
    "hidden",
    "description",
    "placeholder",
    "object_type_id",
    "default_value",
]


def load_service_key() -> str:
    load_dotenv()
    service_key = os.environ.get("HUBSPOT_SERVICE_KEY")
    if not service_key:
        sys.exit(
            "Error: HUBSPOT_SERVICE_KEY is not set.\n"
            "Copy .env.example to .env and paste in your HubSpot Service Key."
        )
    return service_key


def build_session(service_key: str) -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "Authorization": f"Bearer {service_key}",
            "Content-Type": "application/json",
        }
    )
    return session


def fetch_forms(session: requests.Session, archived: bool) -> list[dict]:
    """Fetch all forms for a given archived state, following pagination."""
    forms = []
    after = None

    while True:
        params = {
            "limit": PAGE_LIMIT,
            "archived": str(archived).lower(),
            "formTypes": "all",
        }
        if after:
            params["after"] = after

        data = _get_with_retries(session, FORMS_ENDPOINT, params)
        forms.extend(data.get("results", []))

        after = data.get("paging", {}).get("next", {}).get("after")
        if not after:
            break

    return forms


def _get_with_retries(session: requests.Session, url: str, params: dict) -> dict:
    for attempt in range(MAX_RETRIES):
        response = session.get(url, params=params)

        if response.status_code == 429:
            wait_seconds = 2 ** attempt
            print(f"Rate limited, retrying in {wait_seconds}s...")
            time.sleep(wait_seconds)
            continue

        if not response.ok:
            sys.exit(
                f"Error: HubSpot API request failed "
                f"({response.status_code}): {response.text}"
            )

        return response.json()

    sys.exit("Error: HubSpot API rate limit retries exhausted.")


def flatten_fields(form: dict) -> list[dict]:
    """Flatten a form's fieldGroups into one row per field."""
    rows = []
    form_id = form.get("id")
    form_name = form.get("name")

    for group_index, group in enumerate(form.get("fieldGroups", [])):
        group_type = group.get("groupType")
        for field in group.get("fields", []):
            default_value = field.get("defaultValue", field.get("defaultValues"))
            if isinstance(default_value, (list, dict)):
                default_value = json.dumps(default_value)

            rows.append(
                {
                    "form_id": form_id,
                    "form_name": form_name,
                    "group_index": group_index,
                    "group_type": group_type,
                    "field_name": field.get("name"),
                    "field_label": field.get("label"),
                    "field_type": field.get("fieldType"),
                    "required": field.get("required"),
                    "hidden": field.get("hidden"),
                    "description": field.get("description"),
                    "placeholder": field.get("placeholder"),
                    "object_type_id": field.get("objectTypeId"),
                    "default_value": default_value,
                }
            )

    return rows


def write_forms_csv(forms: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FORMS_CSV_FIELDS)
        writer.writeheader()
        for form in forms:
            field_groups = form.get("fieldGroups", [])
            field_count = sum(len(group.get("fields", [])) for group in field_groups)
            writer.writerow(
                {
                    "form_id": form.get("id"),
                    "name": form.get("name"),
                    "form_type": form.get("formType"),
                    "created_at": form.get("createdAt"),
                    "updated_at": form.get("updatedAt"),
                    "archived": form.get("archived"),
                    "field_group_count": len(field_groups),
                    "field_count": field_count,
                }
            )


def write_fields_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS_CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    service_key = load_service_key()
    session = build_session(service_key)

    print("Fetching active forms...")
    forms = fetch_forms(session, archived=False)

    print("Fetching archived forms...")
    forms.extend(fetch_forms(session, archived=True))

    field_rows = []
    for form in forms:
        field_rows.extend(flatten_fields(form))

    write_forms_csv(forms, FORMS_CSV_PATH)
    write_fields_csv(field_rows, FIELDS_CSV_PATH)

    print(f"Exported {len(forms)} forms to {FORMS_CSV_PATH}")
    print(f"Exported {len(field_rows)} fields to {FIELDS_CSV_PATH}")


if __name__ == "__main__":
    main()
