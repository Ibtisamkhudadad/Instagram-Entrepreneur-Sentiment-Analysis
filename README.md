# Instagram Entrepreneur Narrative & Sentiment Analysis

A multi-stage data analytics course project analyzing an entrepreneur's Instagram reel content — combining **web scraping**, **sentiment analysis (Human vs. LLMs)**, and **narrative pattern analysis** of storytelling in short-form video content.

> **Note:** The real Instagram account analyzed in this project has been anonymized throughout the code and reports (referred to generically as "the entrepreneur" / "the dessert brand"), since the original account is a real, identifiable individual. All reel links in the datasets have been replaced with generic IDs (`Reel_01`, `Reel_02`, ...).

## 📌 Project Overview

The project studies 20 reels from a real Pakistani entrepreneur's Instagram account documenting the launch of a food brand from scratch, across three analytical angles:

1. **Scraping** — automating data collection (views, likes, comments, followers) from Instagram using Selenium
2. **Sentiment Analysis** — comparing how a human rater vs. 5 different LLMs (GPT, Claude, Gemini, Llama, Copilot) classify comment sentiment
3. **Narrative Analysis** — identifying storytelling patterns (appeal type, narrative style, transparency, call-to-action) across the reels and reflecting on their audience impact

## 🛠️ Tools & Libraries

- **Python**
- **Selenium** + `webdriver_manager` — browser automation
- **BeautifulSoup** — HTML parsing
- **VADER Sentiment** — baseline sentiment scoring
- **Pandas** — data handling

## 📂 Project Structure

```
scraper/
  └─ reel_scraper.py          → Selenium script that logs into Instagram, opens a reel/profile,
                                  and extracts engagement metrics (views, likes, comments, followers)

data/
  ├─ sentiment_human_vs_llm.csv    → 50 Instagram comments rated by a human and 5 LLMs (Human, GPT, Claude, Gemini, Llama, Copilot)
  ├─ reel_narrative_reasons.csv    → Reasoning/context notes for each of the 20 analyzed reels
  └─ reel_engagement_metrics.csv   → Per-reel narrative tags (Appeal Type, Narrative Style, Transparency, CTA) + engagement metrics

docs/
  ├─ narrative_pattern_analysis.md → Full cross-reel synthesis and critical reflection report
  └─ ERROR_MANUAL.md               → Issues faced during scraping/automation and how they were resolved
```

## 📊 Key Findings

**Human vs. LLM Sentiment Comparison** (50 comments, mixed Roman Urdu/English/Urdu script):
Gemini was the closest match to human sentiment judgments (44/50 correct), followed closely by ChatGPT and Copilot (43/50 each), then Llama (40/50), with Claude lowest at 37/50.

**Narrative Pattern Analysis** (20 reels):
- Dominant pattern: **Challenge-frame + Ongoing Journey narrative with a "Follow the Journey" CTA**, present in 17/20 reels
- Only 3 reels break this pattern — all appearing after the shop location was secured, shifting from an "Ongoing Journey" to "Results in Progress" narrative and from a "Follow Journey" CTA to a "Visit/Purchase" CTA
- Low-transparency reels drew more comments on average than high-transparency ones (24 vs. 15 avg comments)
- The single instructional reel outperformed underdog-framed reels on both views and likes

**Critical Reflection:**
The content shows genuine entrepreneurial transparency in select reels (e.g. disclosing specific costs and equipment decisions), but the dominant "follow my journey" CTA pattern positions the audience more as passive supporters than active learners — suggesting the primary function leans toward audience-building and conversion rather than entrepreneurial education. The daily-update format also carries some risk of reinforcing hustle-culture expectations, since it doesn't show rest or setbacks beyond the business itself.

## 👤 My Contribution

Built the Selenium scraping script, designed and ran the human-vs-LLM sentiment comparison, and conducted the full narrative pattern analysis and critical reflection across all 20 reels.

## ⚠️ Notes

- The scraper requires manual Instagram login (via browser prompt) — no credentials are stored or hardcoded anywhere in the script.
- Some engagement metrics (e.g. views on certain reels) were occasionally unavailable due to Instagram's own platform restrictions — this is documented in the Error Manual.
