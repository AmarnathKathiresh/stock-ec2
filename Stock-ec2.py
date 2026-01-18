import requests
import pandas as pd
import logging
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ---------------- LOGGING ----------------
logging.basicConfig(level=logging.INFO)
pd.set_option('display.max_columns', None)

# ---------------- EMAIL FUNCTION ----------------
def send_email(subject, body, receiver_email):
    sender_email = "amarnathkathiresh3@gmail.com"
    password = 'pqvm zqky ljcs afwc'
  # App password from env variable

    if not password:
        raise ValueError("GMAIL_APP_PASSWORD environment variable not set")

    msg = MIMEMultipart()
    msg["From"] = "amarnathkathiresh3@gmail.com"
    msg["To"] = "amarnathkathiresh3@gmail.com"
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, password)
        server.send_message(msg)
        server.quit()
        logging.info("Email sent successfully")
    except Exception as e:
        logging.error(f"Failed to send email: {e}")
        raise


# ---------------- MAIN LOGIC ----------------
try:
    # 1. Get GitHub repo contents
    url = "https://api.github.com/repos/squareshift/stock_analysis/contents/"
    response = requests.get(url)
    response.raise_for_status()

    files = response.json()

    # 2. Get CSV download URLs
    csv_files = [
        file["download_url"]
        for file in files
        if file["name"].endswith(".csv")
    ]

    if not csv_files:
        raise ValueError("No CSV files found in repository")

    # 3. Read metadata
    metadata_url = csv_files.pop(-1)
    metadata_df = pd.read_csv(metadata_url)

    # 4. Read stock CSV files
    dataframes = []

    for csv_url in csv_files:
        file_name = csv_url.split("/")[-1].replace(".csv", "")
        df = pd.read_csv(csv_url)
        df["Symbol"] = file_name
        dataframes.append(df)

    if not dataframes:
        raise ValueError("No stock data loaded")

    # 5. Combine all stock data
    combined_df = pd.concat(dataframes, ignore_index=True)

    # 6. Merge with metadata
    merged_df = pd.merge(
        combined_df,
        metadata_df,
        on="Symbol",
        how="left"
    )

    # 7. Convert timestamp column
    merged_df["timestamp"] = pd.to_datetime(merged_df["timestamp"])

    # 8. Filter by date range
    filtered_df = merged_df[
        (merged_df["timestamp"] >= "2021-01-01") &
        (merged_df["timestamp"] <= "2021-05-26")
    ]

    # 9. Sector-level aggregation
    result_time = filtered_df.groupby("Sector").agg({
        "open": "mean",
        "close": "mean",
        "high": "max",
        "low": "min",
        "volume": "mean"
    }).reset_index()

    # 10. Filter required sectors
    list_sector = ["TECHNOLOGY", "FINANCE"]
    final_df = result_time[
        result_time["Sector"].isin(list_sector)
    ].reset_index(drop=True)

    print("Filtered Sector Analysis:\n")
    print(final_df)

    # 11. Success email
    subject = "Stock Analysis Script Executed Successfully"
    body = (
        "Stock analysis completed successfully.\n\n"
        f"{final_df.to_string(index=False)}"
    )

    send_email(subject, body, "rjraman100@gmail.com")

except Exception as e:
    logging.error(f"Script failed: {e}")
    try:
        send_email(
            "Stock Analysis Script FAILED",
            str(e),
            "amarnathkathiresh3@gmail.com"
        )
    except:
        pass
