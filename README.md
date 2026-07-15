# HubSpot Forms Export

A Python script that exports all forms and their fields from a HubSpot portal into CSV files.

## Getting a Service Key

1. In your HubSpot portal, go to **Settings** (or **Development**) → **Keys** → **Service Keys**.
2. Click **Create a service key**.
3. Grant it the **`forms`** scope.
4. Click **Create**, then immediately copy the key value — treat it like a password.

## Usage

1. Create a virtual env:

   ```bash
   uv venv
   ```

2. Install dependencies:

   ```bash
   uv pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and paste in your key:

   ```
   HUBSPOT_SERVICE_KEY=your-service-key-here
   ```

4. Run the export:

   ```bash
   uv run export_hubspot_forms.py
   ```

This writes `exports/forms.csv` and `exports/form_fields.csv`.
