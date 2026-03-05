# Google Service Account Credentials

Place your `google_service_account.json` file here.

## Setup Steps

1. Go to https://console.cloud.google.com/
2. Create a project (or select existing)
3. Enable **Google Sheets API**
4. Navigate to: IAM & Admin → Service Accounts → Create Service Account
5. Name it (e.g. `findme-sheets-bot`) → click **Done**
6. Click on the new service account → Keys → Add Key → Create new key → **JSON**
7. Save the downloaded JSON file as `credentials/google_service_account.json`
8. Open your Google Sheet, click **Share**, and add the service account email  
   (looks like `name@project-id.iam.gserviceaccount.com`) with **Editor** access
9. Copy the Sheet ID from the URL:  
   `https://docs.google.com/spreadsheets/d/**<SHEET_ID>**/edit`
10. Add to your `.env`:
    ```
    GOOGLE_SHEET_ID=<SHEET_ID>
    GOOGLE_SERVICE_ACCOUNT_JSON=credentials/google_service_account.json
    ```

## Verify

```bash
python execution/sheets_logger.py status
python execution/main.py sheets-status
```

## Never commit credentials to git!

The `.gitignore` should include `credentials/*.json`
