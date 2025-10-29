import os
import time
import shutil
import tempfile
from selenium import webdriver
from selenium.webdriver import ActionChains
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchWindowException, WebDriverException
from selenium.common.exceptions import TimeoutException
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Login credentials and config
LOGIN_EMAIL = ""
LOGIN_PASSWORD = ""
PROGRAM_IDS = [13296, 13302, 13362, 13368, 13410, 13416, 13455, 13473, 13569, 13605, 13688, 13694, 13763, 13769, 13805, 13883, 13943, 14067, 14139, 14304, 14333, 14487, 14576, 14628, 14847, 14958, 15225, 15231, 15255, 15267, 15309, 15360, 15413, 15461, 15488, 15509, 15521, 15527, 15635, 15737, 15743, 15821, 15890, 16016, 16103, 16319, 16464, 16545, 16633, 16669, 16731, 16855, 16861, 16945, 16951, 17073, 17079, 17085, 17091, 17097, 17271, 17277, 17283, 17289, 17335, 17341, 17347, 17406, 17532, 17562, 17568, 17610, 17823, 17829, 17850, 17856, 18016, 18022, 18111, 18117, 18207, 18213, 18283, 18349, 18355, 18427, 18457, 18487, 18493, 18499, 18505, 18701, 18713, 18725, 18812, 19243, 19875, 20034, 20180, 20364, 20418, 20424, 20460, 20490, 20520, 20592, 20598, 20688, 20694]
  # Replace with your actual program IDs
CHROME_PROFILE_DIR = "/home/faizaan/.config/google-chrome"
CHROME_PROFILE_NAME = "Profile 7"
DOWNLOAD_DIR = "/home/faizaan/Desktop/Pardot_Data/engagement_files"

def setup_driver():
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")  # Sometimes needed in Linux
    options.add_argument("--disable-software-rasterizer")
    options.add_argument("--remote-debugging-port=9222")  # For debugging
    options.add_argument("--user-data-dir=/tmp/chrome-data")  # Temp user data

    prefs = {
        "download.default_directory": DOWNLOAD_DIR,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True
    }
    options.add_experimental_option("prefs", prefs)

    return webdriver.Chrome(options=options)

def login_with_salesforce(driver):
    driver.get("https://pi.pardot.com")

    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "app")))
        print("✅ Already logged into Pardot. Dashboard loaded.")
        return
    except TimeoutException:
        print("🔐 Not logged in. Checking for 'Log In with Salesforce'...")

    try:
        login_link = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.LINK_TEXT, "Log In with Salesforce"))
        )
        login_link.click()
    except TimeoutException:
        print("⚠️ Login link not found, trying to access engagement studio directly...")
        return  # Will handle access later during loop

    WebDriverWait(driver, 10).until(lambda d: len(d.window_handles) > 1)
    main_window = driver.current_window_handle
    login_window = [w for w in driver.window_handles if w != main_window][0]
    driver.switch_to.window(login_window)

    try:
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.ID, "username"))).send_keys(LOGIN_EMAIL)
        driver.find_element(By.ID, "password").send_keys(LOGIN_PASSWORD)
        driver.find_element(By.ID, "Login").click()
    except TimeoutException:
        print("⚠️ Login form timeout. Assuming session is valid.")

    print("⏳ Waiting for MFA...")
    timeout = time.time() + 180
    while time.time() < timeout:
        try:
            if "pardot.com" in driver.current_url.lower():
                print("✅ Redirected to Pardot.")
                break
        except WebDriverException:
            pass
        time.sleep(2)
    else:
        print("❌ Timed out after MFA.")
        driver.quit()
        exit(1)

    driver.switch_to.window(main_window)
    print("✅ MFA passed and control returned to main window.")

def download_report(driver, program_id):
    report_url = f"https://pi.pardot.com/engagementStudio/studio#/{program_id}/reporting"
    print(f"\n📄 Navigating to: {report_url}")
    driver.get(report_url)

    try:
        # 🔄 Wait for any iframe to load
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.TAG_NAME, "iframe"))
        )
        print("🪟 iFrame detected")

        # 🔀 Switch to iframe
        iframe = driver.find_elements(By.TAG_NAME, "iframe")[0]
        driver.switch_to.frame(iframe)
        print("↪️ Switched to iframe")

        # ✅ Wait for UI to load
        WebDriverWait(driver, 40).until(
            EC.presence_of_element_located((By.XPATH, "//li[@data-qa='program-tools-menu']"))
        )
        print("✅ Report UI loaded inside iframe")

        try:
            # 🔧 Try clicking the Tools button
            tools_button = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//button[@data-qa='program-tools-menu-toggle']"))
            )
            driver.execute_script("arguments[0].scrollIntoView(true);", tools_button)
            driver.execute_script("arguments[0].click();", tools_button)
            print("🛠️ Clicked Tools")

            # 📥 Click Export CSV
            csv_export_item = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, "//li[@data-qa='program-tools-menu-csv-export']/a"))
            )
            driver.execute_script("arguments[0].click();", csv_export_item)
            print("📥 Clicked Export CSV")

            # 🕓 Wait for download to complete
            downloaded_file = wait_for_download_complete(DOWNLOAD_DIR)
            if downloaded_file:
                new_filename = os.path.join(DOWNLOAD_DIR, f"engagement_report_{program_id}.csv")
                shutil.move(downloaded_file, new_filename)
                print(f"✅ Saved as: {new_filename}")
            else:
                print(f"❌ Download timeout for Program ID {program_id}")

        except TimeoutException:
            print(f"⚠️ Tools button not found for Program ID {program_id} — skipping")
        except Exception as inner_e:
            print(f"❌ Error during Tools/Export for Program ID {program_id}: {str(inner_e)}")

        driver.switch_to.default_content()

    except TimeoutException as e:
        print(f"⚠️ Timeout loading iframe or UI for Program ID {program_id}: {str(e)}")
        driver.save_screenshot(f"timeout_{program_id}.png")
        with open(f"timeout_{program_id}.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)

    except Exception as e:
        print(f"❌ Unexpected error for Program ID {program_id}: {str(e)}")
        driver.save_screenshot(f"error_{program_id}.png")



def wait_for_download_complete(download_dir, timeout=60):
    print("⏳ Waiting for CSV download...")
    end_time = time.time() + timeout
    while time.time() < end_time:
        files = [f for f in os.listdir(download_dir) if f.endswith(".csv") and not f.endswith(".crdownload")]
        if files:
            for file in files:
                file_path = os.path.join(download_dir, file)
                if os.path.isfile(file_path) and time.time() - os.path.getmtime(file_path) > 2:
                    return file_path
        time.sleep(1)
    return None

def download_all_engagement_reports():
    driver = setup_driver()
    try:
        login_with_salesforce(driver)
        for pid in PROGRAM_IDS:
            download_report(driver, pid)
    finally:
        driver.quit()
        print("✅ All downloads completed.")

if __name__ == "__main__":
    download_all_engagement_reports()


