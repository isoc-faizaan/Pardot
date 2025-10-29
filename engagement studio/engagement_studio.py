import os
import requests
import pandas as pd

# Constants (replace these with actual values)
CLIENT_ID = ""
CLIENT_SECRET = ""
REFRESH_TOKEN = ""
BUSINESS_UNIT_ID = ""
CSV_FOLDER_PATH = "/home/jayachandra/Desktop/automation_pardot/engagement_studio"  # Ensure this path exists

# Authenticate with Salesforce using Refresh Token
def authenticate():
    auth_url = "https://login.salesforce.com/services/oauth2/token"
    payload = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "grant_type": "refresh_token",
        "refresh_token": REFRESH_TOKEN,
    }

    response = requests.post(auth_url, data=payload)
    if response.status_code != 200:
        raise Exception(f"Authentication failed: {response.json()}")
    return response.json()["access_token"]

# Fetch data from Pardot API
def fetch_pardot_data(endpoint_url, auth_header):
    data = pd.DataFrame()
    while endpoint_url:
        response = requests.get(endpoint_url, headers=auth_header)
        if response.status_code != 200:
            raise Exception(f"API request failed: {response.json()}")
        response_json = response.json()
        res = response_json.get("values", [])
        if not res:
            break
        new_data = pd.DataFrame(res)
        data = pd.concat([data, new_data], axis=0, ignore_index=True)
        endpoint_url = response_json.get("nextPageUrl")
    return data

# Main script
def main():
    access_token = authenticate()
    auth_header = {
        "Authorization": f"Bearer {access_token}",
        "Pardot-Business-Unit-Id": BUSINESS_UNIT_ID,
    }

    # Define API endpoints to fetch data
    endpoints = [
        "https://pi.pardot.com/api/v5/objects/engagement-studio-programs?fields=id"
    ]

    for endpoint in endpoints:
        data = fetch_pardot_data(endpoint, auth_header)

        # Extract only the 'id' column
        if 'id' in data.columns:
            ids = data['id']
            print("ID values:")
            print(ids.to_list())
            print(f"\nTotal number of IDs: {len(ids)}")
        else:
            print("No 'id' field found in the data.")


if __name__ == "__main__":
    main()
