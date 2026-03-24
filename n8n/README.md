# n8n Integration

## Using scrape-ai with n8n

### Workflow: Schedule → scrape-ai → Airtable

**What it does:**
1. Runs on a cron schedule (e.g., daily)
2. Reads target URLs and extraction queries from a Google Sheet
3. Calls scrape-ai for each URL
4. Writes extracted data to Airtable
5. Sends Slack notification with summary

### Setup
1. Install scrape-ai: `pip install -e .`
2. Import `workflow.json` into n8n
3. Configure your target URLs in the Google Sheet
4. Set up Airtable base and Slack channel

### Alternative: Direct Claude API
See `../../../n8n-ai-workflows/workflows/03-ai-web-scraper/` for a pure n8n version.
