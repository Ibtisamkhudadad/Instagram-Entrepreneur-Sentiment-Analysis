# Error Manual

Issues faced while building and testing the Instagram reel scraping and analysis system, along with how each was resolved.

### Error 1: Selenium Installation Error
The project could not run initially because the Selenium package was missing from the Python environment.
**Fix:** Installed Selenium using `pip install selenium`.

### Error 2: Chrome Driver Error
Chrome was not opening properly during automation — usually caused by a mismatch between the installed Chrome browser version and the WebDriver version.
**Fix:** Updated Chrome and installed the matching WebDriver version (handled automatically via `webdriver_manager`).

### Error 3: CSV Saving Error
Extracted data wasn't saving into CSV files because the folder path was incorrect.
**Fix:** Created a dedicated output folder and corrected the file path in the script.

### Error 4: Instagram Loading Issue
Instagram pages, especially reels, sometimes loaded slowly, causing the script to proceed before content was fully loaded.
**Fix:** Increased wait time using `time.sleep()` at key steps, and added explicit `WebDriverWait` conditions.

### Error 5: Data Extraction Issue
Some reels returned "Not Found" for comment counts — caused by elements not loading properly or being restricted by Instagram.
**Fix:** Improved scrolling and extraction logic with multiple fallback patterns (JSON blobs, aria-labels, visible text matching). Some data still remains unavailable in certain cases due to Instagram's own platform limitations.
