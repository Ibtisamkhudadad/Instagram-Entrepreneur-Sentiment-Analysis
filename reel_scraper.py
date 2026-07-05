from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import pandas as pd
import time
import re
import os
import json
# =====================================
# URLS  — change these as needed
# =====================================
REEL_URL    = "https://www.instagram.com/reel/<REEL_SHORTCODE>/"
PROFILE_URL = "https://www.instagram.com/<entrepreneur_username>/"
# =====================================
# CHROME OPTIONS
# =====================================
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
options.add_argument("--disable-notifications")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option("useAutomationExtension", False)
# =====================================
# HELPER — safe WebDriverWait wrapper
# =====================================
def wait_for_body(driver, timeout=20):
    """Wait until <body> has visible text (page loaded enough to scrape)."""
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: len(d.find_element(By.TAG_NAME, "body").text.strip()) > 100
        )
    except TimeoutException:
        pass  # proceed anyway with whatever loaded
def safe_get(driver, url, timeout=40):
    """Navigate to URL, handle TimeoutException gracefully."""
    try:
        driver.set_page_load_timeout(timeout)
        driver.get(url)
    except TimeoutException:
        print(f"[INFO] Page load timed out for {url} — continuing with partial page.")
    except Exception as e:
        print(f"[ERROR] Navigation error: {e}")
def extract_shared_data_json(html):
    """
    Try to pull the __additionalDataLoaded / window._sharedData JSON blobs
    that Instagram embeds in script tags.  Returns a merged dict of all
    parsed JSON objects found, or an empty dict on failure.
    """
    merged = {}
    patterns = [
        r'window\.__additionalDataLoaded\s*\(\s*[^,]+,\s*(\{.*?\})\s*\)\s*;',
        r'window\._sharedData\s*=\s*(\{.*?\})\s*;',
        r'<script type="application/json"[^>]*>(.*?)</script>',
    ]
    for pat in patterns:
        for m in re.finditer(pat, html, re.DOTALL):
            try:
                obj = json.loads(m.group(1))
                merged.update(obj)
            except Exception:
                pass
    return merged
# =====================================
# START DRIVER
# =====================================
driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)
# stealth patch — hide webdriver flag
driver.execute_cdp_cmd(
    "Page.addScriptToEvaluateOnNewDocument",
    {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"}
)
# =====================================
# LOGIN MANUALLY
# =====================================
safe_get(driver, "https://www.instagram.com/")
print("\n===================================")
print("LOGIN MANUALLY INTO INSTAGRAM")
print("===================================\n")
input("Press ENTER after login...")
# =====================================
# OPEN REEL
# =====================================
print("\nOpening Reel...\n")
safe_get(driver, REEL_URL)
# Wait for the page body to load
wait_for_body(driver, timeout=25)
time.sleep(6)   # extra settle time for dynamic JS
# Scroll to trigger lazy-loaded comment / view data
try:
    for scroll_y in [800, 1600, 2400, 0]:
        driver.execute_script(f"window.scrollTo(0, {scroll_y});")
        time.sleep(1.5)
except Exception:
    pass
# =====================================
# GET REEL HTML + SOUP
# =====================================
html       = driver.page_source
soup       = BeautifulSoup(html, "html.parser")
body_text  = driver.find_element(By.TAG_NAME, "body").text
# =====================================
# LIKES
# =====================================
likes = "Not Found"
likes_patterns = [
    r'"like_count"\s*:\s*(\d+)',
    r'"edge_media_preview_like"\s*:\s*\{\s*"count"\s*:\s*(\d+)',
    r'"likeCount"\s*:\s*(\d+)',
]
for pattern in likes_patterns:
    match = re.search(pattern, html)
    if match:
        likes = match.group(1)
        break
# Visible-text fallback
if likes == "Not Found":
    vis_match = re.search(r'([\d,\.]+[KkMm]?)\s*[Ll]ike', body_text)
    if vis_match:
        likes = vis_match.group(1)
# =====================================
# COMMENTS COUNT
# =====================================
comments_count = "Not Found"
comments_patterns = [
    r'"comment_count"\s*:\s*(\d+)',
    r'"edge_media_to_parent_comment"\s*:\s*\{\s*"count"\s*:\s*(\d+)',
    r'"commentCount"\s*:\s*(\d+)',
]
for pattern in comments_patterns:
    match = re.search(pattern, html)
    if match:
        comments_count = match.group(1)
        break
# =====================================
# VIEWS  (public reels show e.g. "75.7K views")
# =====================================
views = "Not Found"
# 1) JSON blob inside HTML (raw numbers)
view_json_patterns = [
    r'"video_view_count"\s*:\s*(\d+)',
    r'"video_play_count"\s*:\s*(\d+)',
    r'"play_count"\s*:\s*(\d+)',
    r'"view_count"\s*:\s*(\d+)',
    r'"viewCount"\s*:\s*(\d+)',
    r'"playCount"\s*:\s*(\d+)',
]
for pattern in view_json_patterns:
    match = re.search(pattern, html)
    if match:
        views = match.group(1)
        break
# 2) aria-label on any tag  e.g. aria-label="75,732 views"
if views == "Not Found":
    aria_match = re.search(
        r'aria-label=["\']([^"\']*?[Vv]iews?[^"\']*?)["\']',
        html
    )
    if aria_match:
        m2 = re.search(r'([\d,\.]+[KkMm]?)', aria_match.group(1))
        if m2:
            views = m2.group(1).replace(",", "")
# 3) BeautifulSoup aria-label scan on all tags
if views == "Not Found":
    for tag in soup.find_all(True):
        label = tag.get("aria-label", "")
        if label and re.search(r'[Vv]iew', label):
            m = re.search(r'([\d,\.]+[KkMm]?)', label)
            if m:
                views = m.group(1).replace(",", "")
                break
# 4) Visible body text — covers "76.9K views" shown on screen
if views == "Not Found":
    for pattern in [r'([\d,\.]+[KkMm]?)\s*[Vv]iews?', r'([\d,\.]+[KkMm]?)\s*[Pp]lays?']:
        match = re.search(pattern, body_text)
        if match:
            views = match.group(1).replace(",", "")
            break
# 5) Exact tag text match  e.g. a <span> that says "76.9K views"
if views == "Not Found":
    for tag in soup.find_all(["span", "div", "a", "p"]):
        txt = tag.get_text(strip=True)
        m = re.search(r'^([\d,\.]+[KkMm]?)\s*[Vv]iews?$', txt)
        if m:
            views = m.group(1).replace(",", "")
            break
# 6) Re-scroll and retry once more
if views == "Not Found":
    try:
        for scroll_y in [500, 1200, 0]:
            driver.execute_script(f"window.scrollTo(0, {scroll_y});")
            time.sleep(1.2)
        html2      = driver.page_source
        body_text2 = driver.find_element(By.TAG_NAME, "body").text
        m = re.search(r'([\d,\.]+[KkMm]?)\s*[Vv]iews?', body_text2)
        if m:
            views = m.group(1).replace(",", "")
        if views == "Not Found":
            for pattern in view_json_patterns:
                match = re.search(pattern, html2)
                if match:
                    views = match.group(1)
                    break
    except Exception:
        pass
# Final — no manual input, just mark as unavailable
if views == "Not Found":
    views = "Not Publicly Available"
# =====================================
# SHARES / SAVES / REPOSTS
# =====================================
shares  = "Not Publicly Available"
saves   = "Not Publicly Available"
reposts = "Not Publicly Available"
share_match   = re.search(r'"share_count"\s*:\s*(\d+)', html)
save_match    = re.search(r'"save_count"\s*:\s*(\d+)', html)
repost_match  = re.search(r'"repost_count"\s*:\s*(\d+)', html)
# aria-label attempts
aria_share  = re.search(r'aria-label=["\']?([\d,]+)\s*[Ss]hares?["\']?', html)
aria_save   = re.search(r'aria-label=["\']?([\d,]+)\s*[Ss]aves?["\']?', html)
if share_match:
    shares = share_match.group(1)
elif aria_share:
    shares = aria_share.group(1).replace(",", "")
if save_match:
    saves = save_match.group(1)
elif aria_save:
    saves = aria_save.group(1).replace(",", "")
if repost_match:
    reposts = repost_match.group(1)
# =====================================
# COMMENTS EXTRACTION — clean only real comments
# =====================================
# Broad junk-phrase list (UI navigation, labels, etc.)
JUNK_PHRASES = {
    "meta", "privacy", "terms", "help", "instagram", "threads",
    "sign up", "log in", "log out", "reply", "replies",
    "follow", "following", "followers", "message", "share",
    "send", "save", "more", "view", "profile", "photo",
    "video", "reel", "story", "highlights", "explore",
    "notifications", "search", "home", "create",
    "direct", "settings", "report", "block", "about",
    "accessibility", "copyright", "contact",
}
def is_junk(text: str) -> bool:
    lower = text.lower().strip()
    # too short
    if len(lower) < 4:
        return True
    # purely numeric / punctuation / emoji-only
    if re.fullmatch(r'[\d\W]+', lower):
        return True
    # matches a known junk phrase exactly or contains it
    for phrase in JUNK_PHRASES:
        if phrase == lower or lower.startswith(phrase + " ") or (" " + phrase) in lower:
            return True
    # looks like a username (@something)
    if lower.startswith("@"):
        return True
    # looks like a timestamp  e.g. "3w", "2d", "5h", "1 day ago"
    if re.fullmatch(r'\d+\s*(w|d|h|m|s|week|day|hour|min|sec)s?\s*(ago)?', lower):
        return True
    # very short single token (likely UI button label)
    if len(lower.split()) == 1 and len(lower) < 6:
        return True
    return False
raw_comments = []
# Primary: span elements (Instagram renders comments inside spans)
for span in soup.find_all("span"):
    text = span.get_text(strip=True)
    if not is_junk(text):
        raw_comments.append(text)
# Fallback: body lines
if len(raw_comments) < 5:
    for line in body_text.split("\n"):
        line = line.strip()
        if not is_junk(line):
            raw_comments.append(line)
# Deduplicate preserving order
seen = set()
comments_list = []
for c in raw_comments:
    if c not in seen:
        seen.add(c)
        comments_list.append(c)
# Keep at most 50 real comments
comments_list = comments_list[:50]
# =====================================
# SENTIMENT ANALYSIS
# =====================================
analyzer = SentimentIntensityAnalyzer()
# Extended keyword lists (English + Roman Urdu)
POSITIVE_KEYWORDS = {
    # English
    "good", "great", "awesome", "love", "nice", "amazing", "excellent",
    "beautiful", "best", "fantastic", "wonderful", "perfect", "brilliant",
    "superb", "impressive", "outstanding", "loved", "enjoy", "enjoyed",
    # Roman Urdu
    "mast", "acha", "accha", "zabardast", "badhiya", "lajawaab",
    "kamaal", "wah", "shukriya", "mashallah", "masha allah",
    "alhamdulillah", "tarrif", "tarif", "jhandoo nahi",
}
NEGATIVE_KEYWORDS = {
    # English
    "bad", "hate", "worst", "terrible", "awful", "horrible", "stupid",
    "boring", "useless", "disgusting", "ugly", "trash", "fake", "fraud",
    # Roman Urdu slang
    "bakwas", "pagal", "harami", "lanat", "ganda", "bekar",
    "fazool", "faltu", "sharam", "nautanki", "jhooth",
    "besharam", "jhootay", "bewakoof", "gadha",
}
positive_comments = 0
negative_comments = 0
neutral_comments  = 0
for comment in comments_list:
    lower_comment = comment.lower()
    # Keyword check first (handles Roman Urdu VADER can't)
    if any(kw in lower_comment for kw in POSITIVE_KEYWORDS):
        positive_comments += 1
        continue
    if any(kw in lower_comment for kw in NEGATIVE_KEYWORDS):
        negative_comments += 1
        continue
    # VADER for English
    score    = analyzer.polarity_scores(comment)
    compound = score["compound"]
    if compound >= 0.05:
        positive_comments += 1
    elif compound <= -0.05:
        negative_comments += 1
    else:
        neutral_comments += 1
# =====================================
# SENTIMENT SANITY FIX
# (ensure totals don't exceed real comment count)
# =====================================
try:
    total_real = int(comments_count)
    total_sentiment = positive_comments + negative_comments + neutral_comments
    if total_sentiment > total_real:
        extra = total_sentiment - total_real
        # Reduce neutral first, then negative, then positive
        for attr in ["neutral_comments", "negative_comments", "positive_comments"]:
            val = locals()[attr]
            reduction = min(val, extra)
            locals()  # refresh
            if attr == "neutral_comments":
                neutral_comments  = max(0, neutral_comments  - reduction)
            elif attr == "negative_comments":
                negative_comments = max(0, negative_comments - reduction)
            elif attr == "positive_comments":
                positive_comments = max(0, positive_comments - reduction)
            extra -= reduction
            if extra <= 0:
                break
except Exception:
    pass  # comments_count not numeric — skip correction
# =====================================
# OPEN PROFILE
# =====================================
print("\nOpening Profile...\n")
safe_get(driver, PROFILE_URL)
wait_for_body(driver, timeout=25)
time.sleep(8)
# Refresh once to bypass temporary loading issues
driver.refresh()
wait_for_body(driver, timeout=25)
time.sleep(5)
profile_html = driver.page_source
profile_soup = BeautifulSoup(profile_html, "html.parser")
body_profile = driver.find_element(By.TAG_NAME, "body").text
# =====================================
# POSTS
# =====================================
posts = "Not Found"
# Pattern 1 — visible text  e.g. "142 posts"
posts_patterns = [
    r'([\d,]+)\s+[Pp]osts?',
]
for pattern in posts_patterns:
    match = re.search(pattern, body_profile, re.IGNORECASE)
    if match:
        posts = match.group(1).replace(",", "")
        break
# Pattern 2 — JSON blob
if posts == "Not Found":
    json_match = re.search(
        r'"edge_owner_to_timeline_media"\s*:\s*\{\s*"count"\s*:\s*(\d+)',
        profile_html
    )
    if json_match:
        posts = json_match.group(1)
# Pattern 3 — meta description  "142 Posts…"
if posts == "Not Found":
    meta = profile_soup.find("meta", {"name": "description"})
    if meta:
        m = re.search(r'([\d,]+)\s*[Pp]osts?', meta.get("content", ""))
        if m:
            posts = m.group(1).replace(",", "")
# =====================================
# FOLLOWERS
# =====================================
followers = "Not Found"
followers_patterns = [
    r'([\d,\.]+[KkMm]?)\s+[Ff]ollowers?',
]
for pattern in followers_patterns:
    match = re.search(pattern, body_profile, re.IGNORECASE)
    if match:
        followers = match.group(1)
        break
# JSON fallback
if followers == "Not Found":
    json_match = re.search(
        r'"edge_followed_by"\s*:\s*\{\s*"count"\s*:\s*(\d+)',
        profile_html
    )
    if json_match:
        followers = json_match.group(1)
# meta description fallback
if followers == "Not Found":
    meta = profile_soup.find("meta", {"name": "description"})
    if meta:
        m = re.search(r'([\d,\.]+[KkMm]?)\s*[Ff]ollowers?', meta.get("content", ""))
        if m:
            followers = m.group(1)
# =====================================
# FOLLOWING
# =====================================
following = "Not Found"
# Try multiple regex patterns on body text
following_patterns = [
    r'([\d,\.]+[KkMm]?)\s+[Ff]ollowing',
    r'[Ff]ollowing\s+([\d,\.]+[KkMm]?)',
    r'([\d,\.]+)\s*following',
]
for pattern in following_patterns:
    match = re.search(pattern, body_profile, re.IGNORECASE)
    if match:
        following = match.group(1)
        break
# JSON blob fallback
if following == "Not Found":
    json_match = re.search(
        r'"edge_follow"\s*:\s*\{\s*"count"\s*:\s*(\d+)',
        profile_html
    )
    if json_match:
        following = json_match.group(1)
# aria-label fallback
if following == "Not Found":
    aria_match = re.search(
        r'aria-label=["\']?([\d,\.]+[KkMm]?)\s*[Ff]ollowing["\']?',
        profile_html
    )
    if aria_match:
        following = aria_match.group(1)
# meta description fallback — Instagram always puts stats here
if following == "Not Found":
    meta = profile_soup.find("meta", {"name": "description"})
    if meta:
        content = meta.get("content", "")
        m = re.search(r'([\d,\.]+[KkMm]?)\s*[Ff]ollowing', content)
        if m:
            following = m.group(1)
# Scan all <a> and <span> tags — Instagram puts stat links in <a> tags
if following == "Not Found":
    for tag in profile_soup.find_all(["a", "span", "div"]):
        txt = tag.get_text(strip=True)
        # look for pattern like "Following" label next to a number
        if re.search(r'^[\d,\.]+[KkMm]?$', txt):
            next_sib = tag.find_next_sibling()
            if next_sib and "following" in next_sib.get_text(strip=True).lower():
                following = txt
                break
        # or the number is inside a parent that also contains "Following"
        parent = tag.parent
        if parent:
            parent_text = parent.get_text(" ", strip=True)
            m = re.search(r'([\d,\.]+[KkMm]?)\s*[Ff]ollowing', parent_text)
            if m:
                following = m.group(1)
                break
# =====================================
# FIRST / LAST POST DATES
# (These are not reliably scraped from the public page;
#  we keep them as manual placeholders.)
# =====================================
first_post_date = "June 10, 2025"   # update manually if needed
last_post_date  = "3 days ago"      # update manually if needed
# =====================================
# FINAL CONSOLE OUTPUT
# =====================================
print("\n" + "=" * 45)
print("         ACCOUNT METRICS")
print("=" * 45)
print(f"  Posts         : {posts}")
print(f"  Followers     : {followers}")
print(f"  Following     : {following}")
print(f"  First Post    : {first_post_date}")
print(f"  Last Post     : {last_post_date}")
print("\n" + "=" * 45)
print("         REEL METRICS")
print("=" * 45)
print(f"  Views         : {views}")
print(f"  Likes         : {likes}")
print(f"  Comments Count: {comments_count}")
print(f"  Shares        : {shares}")
print(f"  Saves         : {saves}")
print(f"  Reposts       : {reposts}")
print("\n" + "=" * 45)
print("         SENTIMENT ANALYSIS")
print("=" * 45)
print(f"  Positive      : {positive_comments}")
print(f"  Negative      : {negative_comments}")
print(f"  Neutral       : {neutral_comments}")
print("=" * 45 + "\n")
# =====================================
# CREATE OUTPUT FOLDER
# =====================================
if not os.path.exists("output"):
    os.makedirs("output")
# =====================================
# SAVE DATA  (CSV + Excel)
# =====================================
data = {
    "Posts":              [posts],
    "Followers":          [followers],
    "Following":          [following],
    "First Post Date":    [first_post_date],
    "Last Post Date":     [last_post_date],
    "Views":              [views],
    "Likes":              [likes],
    "Comments Count":     [comments_count],
    "Shares":             [shares],
    "Saves":              [saves],
    "Reposts":            [reposts],
    "Positive Comments":  [positive_comments],
    "Negative Comments":  [negative_comments],
    "Neutral Comments":   [neutral_comments],
}
df = pd.DataFrame(data)
df.to_csv("output/instagram_data.csv",   index=False)
df.to_excel("output/instagram_data.xlsx", index=False)
print("Excel + CSV exported successfully to /output/\n")
# =====================================
# CLOSE DRIVER
# =====================================
time.sleep(3)
driver.quit()