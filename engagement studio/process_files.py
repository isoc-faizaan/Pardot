import os
import pandas as pd
import csv


def extract_data_from_csv(file_path):
    with open(file_path, 'r', encoding='utf-8-sig') as f:
        reader = list(csv.reader(f))

        program_name = None
        step_headers = []
        step_data = []

        for i, row in enumerate(reader):
            # Extract Program Summary
            if "Program Summary" in row:
                program_name = reader[i + 1][0]  # The next row has the actual value

            # Extract Step Header and Step Data
            if "Step Type" in row and "Step Name" in row:
                step_headers = row
                # Look ahead for all the rows with data under this header
                j = i + 1
                while j < len(reader) and reader[j][0] != '' and len(reader[j]) >= len(step_headers):
                    step_data.append(reader[j])
                    j += 1
                break  # we process only the first group of steps

        # If any valid steps were found, build a DataFrame
        rows = []
        for row in step_data:
            row_dict = dict(zip(step_headers, row))
            row_dict["Program Name"] = program_name
            rows.append(row_dict)

        return pd.DataFrame(rows)


def merge_all_csvs_in_folder(folder_path):
    all_dataframes = []
    for filename in os.listdir(folder_path):
        if filename.lower().endswith('.csv'):
            file_path = os.path.join(folder_path, filename)
            try:
                df = extract_data_from_csv(file_path)
                if not df.empty:
                    all_dataframes.append(df)
            except Exception as e:
                print(f"❌ Error processing {filename}: {e}")

    if all_dataframes:
        merged_df = pd.concat(all_dataframes, ignore_index=True)

        # Reorder columns as per your format
        desired_columns = [
            "Program Name", "Step Type", "Step Name", "Asset Name", "Sent", "Skipped",
            "Delivered", "Delivery Rate", "Unique Opens", "Open Rate", "Unique Clicks",
            "CTR", "Click to Open Rate", "Opt-Outs", "Opt-Out Rate", "Total Bounces",
            "Bounce Rate", "Forms Completed", "Form Handlers Completed",
            "Landing Pages Completed", "Custom Redirects Clicked", "Files Downloaded"
        ]
        for col in desired_columns:
            if col not in merged_df.columns:
                merged_df[col] = ''
        merged_df = merged_df[desired_columns]

        merged_df.to_csv("merged_output.csv", index=False)
        print("✅ Merged CSV saved as: merged_output.csv")
    else:
        print("⚠️ No valid data found in any CSV files.")


# 🟢 Replace this with your actual folder path
folder_path = "//home/faizaan/Desktop/Pardot_Data/engagement_files"
merge_all_csvs_in_folder(folder_path)
