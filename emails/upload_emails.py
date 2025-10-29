import os
import boto3
import pandas as pd
import psycopg2
from io import StringIO
import re
# Configuration
aws_access_key_id = ''
aws_secret_access_key = ''
s3_bucket = 'production-isocrates-airbyte-bucket'
s3_prefix = 'pardot/'
local_csv_path = '/home/faizaan/Desktop/Pardot_Data/email_stats/email_template.csv'
s3_key = f"{s3_prefix}_emailtemplates_v1.csv"

# Redshift Configuration
region = 'us-east-1'
redshift_table = ''
redshift_host = ''
redshift_dbname = ''
redshift_user = ''
redshift_password = ''
redshift_port = 5439

def list_and_delete_if_exists(s3_client, bucket, key):
    print(f"🔍 Checking if {key} exists in bucket...")
    response = s3_client.list_objects_v2(Bucket=bucket, Prefix=key)
    if 'Contents' in response:
        for obj in response['Contents']:
            if obj['Key'] == key:
                print(f"🗑️ File {key} exists — deleting it...")
                s3_client.delete_object(Bucket=bucket, Key=key)
                print(f"✅ Deleted: {key}")
                return
    print(f"📂 No existing file named '{key}' in S3.")

def upload_to_s3(s3_client, local_path, bucket, key):
    print(f"📤 Uploading {local_path} to s3://{bucket}/{key}...")
    s3_client.upload_file(local_path, bucket, key)
    print("✅ Upload complete.")

def infer_redshift_schema_from_csv(csv_path_or_buffer):
    df = pd.read_csv(csv_path_or_buffer, nrows=100)
    column_types = {
        "Date":"VARCHAR(255)",
        "Subject":"VARCHAR(255)",
        "id":"VARCHAR(255)",
        "Name":"VARCHAR(255)",
        "Sent": "INT",
        "Delivered": "INT",
        "Total_Clicks": "INT",
        "Unique_Clicks": "INT",
        "Soft_Bounced": "INT",
        "Hard_Bounced": "INT",
        "Opt_Outs": "INT",
        "Spam_Complaints": "INT",
        "Opens": "INT",
        "Unique_Opens": "INT",
        "Delivery_Rate": "VARCHAR(255)",
        "Opens_Rate": "VARCHAR(255)",
        "Click_Through_Rate": "VARCHAR(255)",
        "Unique_Click_Through_Rate": "VARCHAR(255)",
        "Click_Open_Ratio": "VARCHAR(255)",
        "Opt_Out_Rate": "VARCHAR(255)",
        "Spam_Complaint_Rate": "VARCHAR(255)"
    }

    redshift_schema = []
    for col in df.columns:
        # Clean column name
        clean_col = re.sub(r'[^a-zA-Z0-9_]', '_', col.strip())
        dtype = column_types.get(clean_col, "VARCHAR(500)")
        redshift_schema.append(f"{clean_col} {dtype}")
    return redshift_schema


def copy_to_redshift(bucket, key, table, aws_key, aws_secret):
    print(f"📥 Copying data from s3://{bucket}/{key} to Redshift table {table}...")
    conn = psycopg2.connect(
        dbname=redshift_dbname,
        user=redshift_user,
        password=redshift_password,
        host=redshift_host,
        port=redshift_port
    )
    cur = conn.cursor()

    try:
        # Load CSV from S3 to infer schema
        s3 = boto3.client('s3', aws_access_key_id=aws_key, aws_secret_access_key=aws_secret, region_name=region)
        obj = s3.get_object(Bucket=bucket, Key=key)
        data = StringIO(obj['Body'].read().decode('utf-8'))
        schema = infer_redshift_schema_from_csv(data)

        # Drop and recreate table
        cur.execute(f"DROP TABLE IF EXISTS {table} Cascade;")
        cur.execute(f"CREATE TABLE {table} ({', '.join(schema)});")
        conn.commit()
        print(f"✅ Table {table} recreated.")

        # Copy data from S3
        copy_sql = f"""
        COPY {table}
        FROM 's3://{bucket}/{key}'
        CREDENTIALS 'aws_access_key_id={aws_key};aws_secret_access_key={aws_secret}'
        CSV IGNOREHEADER 1;
        """
        cur.execute(copy_sql)
        conn.commit()
        print(f"✅ Data copied to {table}.")

    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        cur.close()
        conn.close()

def main():
    # Step 1: Initialize S3 client
    s3 = boto3.client(
        's3',
        aws_access_key_id=aws_access_key_id,
        aws_secret_access_key=aws_secret_access_key,
        region_name=region
    )

    # Step 2: Delete file from S3 if exists
    list_and_delete_if_exists(s3, s3_bucket, s3_key)

    # Step 3: Upload new file
    upload_to_s3(s3, local_csv_path, s3_bucket, s3_key)

    # Step 4: Load to Redshift
    copy_to_redshift(s3_bucket, s3_key, redshift_table, aws_access_key_id, aws_secret_access_key)

if __name__ == "__main__":
    main()
