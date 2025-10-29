import requests
import xml.etree.ElementTree as ET
import pandas as pd
import time

# === CONFIGURATION ===
CLIENT_ID = ""
CLIENT_SECRET = ""
REFRESH_TOKEN = ""
BUSINESS_UNIT_ID = ""

# === TOKEN RETRIEVAL ===
def get_access_token():
    url = "https://login.salesforce.com/services/oauth2/token"
    data = {
        "grant_type": "refresh_token",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN
    }
    response = requests.post(url, data=data)
    response.raise_for_status()
    return response.json()["access_token"]

# === API CALL ===
def fetch_email_stats(access_token, business_id, email_id):
    url = f"https://pi.pardot.com/api/email/version/4/do/stats/id/{email_id}"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Pardot-Business-Unit-Id': business_id,
        'Content-Type': 'application/json'
    }
    params = {'format': 'xml'}
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    # print(response.text)
    return response.text

# === XML PARSER ===
def parse_email_stats(xml_data, email_id):
    try:
        root = ET.fromstring(xml_data)
        stats_node = root.find("stats")
        if stats_node is None:
            return None

        return {
            "id": email_id,
            "sent": stats_node.findtext("sent"),
            "delivered": stats_node.findtext("delivered"),
            "total_clicks": stats_node.findtext("total_clicks"),
            "unique_clicks": stats_node.findtext("unique_clicks"),
            "soft_bounced": stats_node.findtext("soft_bounced"),
            "hard_bounced": stats_node.findtext("hard_bounced"),
            "opt_outs": stats_node.findtext("opt_outs"),
            "spam_complaints": stats_node.findtext("spam_complaints"),
            "opens": stats_node.findtext("opens"),
            "unique_opens": stats_node.findtext("unique_opens"),
            "delivery_rate": stats_node.findtext("delivery_rate"),
            "opens_rate": stats_node.findtext("opens_rate"),
            "click_through_rate": stats_node.findtext("click_through_rate"),
            "unique_click_through_rate": stats_node.findtext("unique_click_through_rate"),
            "click_open_ratio": stats_node.findtext("click_open_ratio"),
            "opt_out_rate": stats_node.findtext("opt_out_rate"),
            "spam_complaint_rate": stats_node.findtext("spam_complaint_rate"),
        }
    except Exception as e:
        print(f"❌ Error parsing XML for ID {email_id}: {e}")
        return None

# === MAIN DRIVER ===
def main(input_file="emailExport.csv", output_file="email_template.csv"):
    access_token = get_access_token()
    df_input = pd.read_csv(input_file)
    # print(df_input)

    # Ensure we drop rows with missing Email Ids
    df_input = df_input.dropna(subset=["Email Id"])
    df_input.rename(columns={"Date / Time": "Date"}, inplace=True)

    stats_list = []
    count=0
    for _, row in df_input.iterrows():
        email_id = row["Email Id"]
        name = row.get("Name", "")
        subject = row.get("Subject", "")
        # date = pd.to_datetime(row.get("Date/Time", "")) # or use 'Date' if that's the column name
        date = row.get("Date", "")
        try:
            print(f"🔍 Fetching stats for ID: {email_id}")
            xml_response = fetch_email_stats(access_token, BUSINESS_UNIT_ID, email_id)
            stats = parse_email_stats(xml_response, email_id)

            if stats:
                stats["Name"] = name
                stats["Subject"] = subject  # <-- Append from CSV
                stats["Date"]=date  # <-- Append from CSV
                # print(stats)
                stats_list.append(stats)
                count=count+1
            else:
                print(f"⚠️  No stats found for ID: {email_id}")
        except requests.exceptions.HTTPError as e:
            print(f"❌ HTTP error for ID {email_id}: {e}")
        except Exception as e:
            print(f"❌ Unexpected error for ID {email_id}: {e}")
        print("Currently in the ID  ",count)
        time.sleep(0.5)

    if stats_list:
        df_output = pd.DataFrame(stats_list)
        df_output.to_csv(output_file, index=False)
        print(f"✅ Stats saved to {output_file}")
        print(f"Total number {count}")
    else:
        print("❌ No data collected.")


if __name__ == "__main__":
    main()
