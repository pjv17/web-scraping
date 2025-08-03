from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import pandas as pd
import time

# Setup browser (headless disabled for debugging)
options = Options()
# options.add_argument('--headless')  # Disable headless mode for troubleshooting
options.add_argument('--disable-gpu')
driver = webdriver.Chrome(options=options)

# URL to the directory page
url = "https://www.ontariosignassociation.com/member-directory"
driver.get(url)
time.sleep(8)  # Let the page load

# Set pagination to 100 entries per page
try:
    select_el = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "span#idPagingData2 select"))
    )
    Select(select_el).select_by_value("100")
    time.sleep(5)  # wait for table to reload
    print("Set page size to 100 entries.")
except Exception as e:
    print(f"[ERROR] Failed to set pagination: {e}")

# Parse main directory for listing info
soup = BeautifulSoup(driver.page_source, 'html.parser')
members = soup.select("#membersTable tbody tr")

profile_links = []
for row in members:
    try:
        company = row.select_one("td.memberDirectoryColumn1 .memberValue h5 a")
        profile_url = company['href'] if company and company['href'].startswith("http") else "https://www.ontariosignassociation.com" + company['href']
        profile_links.append(profile_url)
    except Exception as e:
        print(f"[ERROR] Skipping malformed row: {e}")

print(f"Collected {len(profile_links)} profile links.")

# Visit each profile and scrape data
data = []
for link in profile_links:
    print(f"Visiting: {link}")
    try:
        driver.get(link)
    except Exception as e:
        print(f"[ERROR] Failed to load {link}: {e}")
        continue

    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "FunctionalBlock1_ctl00_ctl00_memberProfile_MemberForm_memberFormRepeater_ctl00_TextBoxLabel10595865"))
        )
        profile_soup = BeautifulSoup(driver.page_source, 'html.parser')

        def extract(selector):
            el = profile_soup.select_one(selector)
            return el.get_text(strip=True) if el else ""

        first_name = extract("#FunctionalBlock1_ctl00_ctl00_memberProfile_MemberForm_memberFormRepeater_ctl00_TextBoxLabel10595865")
        last_name = extract("#FunctionalBlock1_ctl00_ctl00_memberProfile_MemberForm_memberFormRepeater_ctl01_TextBoxLabel10595866")
        company_name = extract("#FunctionalBlock1_ctl00_ctl00_memberProfile_MemberForm_memberFormRepeater_ctl02_TextBoxLabel10595867")
        email = extract("#FunctionalBlock1_ctl00_ctl00_memberProfile_MemberForm_memberFormRepeater_ctl03_TextBoxLabel10779605 a")
        website = extract("#FunctionalBlock1_ctl00_ctl00_memberProfile_MemberForm_memberFormRepeater_ctl04_TextBoxLabel10731987")
        city = extract("#FunctionalBlock1_ctl00_ctl00_memberProfile_MemberForm_memberFormRepeater_ctl08_TextBoxLabel10596140")
        province = extract("#FunctionalBlock1_ctl00_ctl00_memberProfile_MemberForm_memberFormRepeater_ctl09_TextBoxLabel10596141")
        member_type = extract(".wa-profile-membershipLevel")

        data.append({
            "Company Name": company_name,
            "Contact Name": f"{first_name} {last_name}",
            "Phone": "",  # Placeholder if needed later
            "Email": email,
            "City": city,
            "Province": province,
            "Website": website,
            "Member Type": member_type,
        })

    except Exception as e:
        print(f"[ERROR] Scraping error on {link}: {e}")
        continue

# Close browser
driver.quit()

# Save to CSV
df = pd.DataFrame(data)
df.to_csv("osa_full_scrape.csv", index=False)
print("Scraping complete. Saved as 'osa_full_scrape.csv'")