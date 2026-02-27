# Cold Email Outreach System — Implementation Plan

## Architecture Overview

```
prospects.csv / CLI args
        │
        ▼
┌─────────────────┐
│  main.py        │  ← Entry point (CLI + CSV batch)
│  (orchestrator) │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌──────────┐
│screener│ │ analyzer │  ← OpenAI GPT-5 vision (swappable to Claude)
│  .py   │ │   .py    │
└────┬───┘ └────┬─────┘
     │          │
     ▼          ▼
┌────────┐ ┌──────────┐
│Playwright│ │annotator │  ← Pillow: circles, arrows, notes
│screenshots│ │   .py   │
└────────┘ └────┬─────┘
                │
           ┌────┴────┐
           ▼         ▼
      ┌────────┐ ┌────────┐
      │pdf_gen │ │ email  │  ← ReportLab PDF + draft .txt
      │  .py   │ │ draft  │
      └────────┘ │  .py   │
                 └────────┘
```

## Files to Create

### 1. `main.py` — Orchestrator & CLI
- argparse: `--url`, `--name`, `--email`, `--company`, `--csv`
- CSV mode: reads prospects.csv, loops through each row
- Single mode: takes CLI args for one prospect
- Calls pipeline steps in order, saves all output to `output/{company}/`
- Progress logging to terminal

### 2. `screenshotter.py` — Playwright Page Screenshots
- Takes a base URL
- Screenshots 3 pages: homepage, /about (or similar), /services or /contact
- Smart page discovery: tries common paths, falls back to nav link detection
- Full-page screenshots at 1280x800 viewport
- Saves as PNG to `output/{company}/screenshots/`
- Returns list of screenshot paths + page URLs

### 3. `analyzer.py` — AI Vision Analysis
- Sends each screenshot to OpenAI GPT-5 (gpt-5) as base64 image
- Structured prompt asking for design/UX/conversion issues:
  - Weak/missing CTAs
  - No social proof above the fold
  - Poor visual hierarchy
  - Buried contact info
  - Slow-loading hero indicators
  - Mobile layout concerns
  - Color/contrast issues
  - Missing trust signals
- Returns structured JSON: list of issues with coordinates (x,y), type, severity, short note
- **Swappable**: single function `analyze_screenshot()` with model config from .env

### 4. `annotator.py` — Pillow Hand-Drawn Annotations
- Takes screenshot + list of issues with coordinates
- Draws on the image:
  - Hand-drawn-style circles (slightly irregular ellipses) around problem areas
  - Arrows pointing from notes to issues
  - Short text labels with semi-transparent background
  - Red/orange color scheme for visibility
- Numbering system (1, 2, 3...) linking to detailed notes
- Saves annotated screenshots to `output/{company}/annotated/`

### 5. `pdf_generator.py` — ReportLab PDF Compilation
- Cover page: "Website Audit: {company}" + date
- For each page (homepage, about, services):
  - Full annotated screenshot
  - Numbered list of issues with descriptions + recommendations
- Final page: CTA ("Want me to walk through these? Book a 15-min call")
- Clean, professional styling (light theme for email-friendliness)
- Saves to `output/{company}/{company}-website-audit.pdf`

### 6. `email_drafter.py` — Cold Email Generator
- Templates with personalization: {name}, {company}, {url}, {top_issues}
- Short, casual tone matching the example in the brief
- Picks top 2-3 issues for the email body teaser
- Saves draft to `output/{company}/email_draft.txt`
- Also saves subject line separately

### 7. `config.py` — Centralized Configuration
- Loads .env: API keys, model selection
- Default paths, viewport settings, timeout values
- Model switcher: OpenAI ↔ Anthropic with one env var change

### 8. `.env` — Environment Variables
```
OPENAI_API_KEY=sk-...
# ANTHROPIC_API_KEY=sk-ant-...   (uncomment when ready)
AI_PROVIDER=openai               (switch to "anthropic" later)
AI_MODEL=gpt-5                   (or claude-sonnet-4-6)
```

### 9. `requirements.txt` — Python Dependencies
```
playwright
Pillow
reportlab
openai
anthropic
python-dotenv
```

### 10. `prospects_example.csv` — Example CSV Template
```
name,email,website_url,company_name
John Smith,john@example.com,https://acmeplumbing.com,Acme Plumbing
```

## Output Structure
```
output/
  acme-plumbing/
    screenshots/
      homepage.png
      about.png
      services.png
    annotated/
      homepage_annotated.png
      about_annotated.png
      services_annotated.png
    acme-plumbing-website-audit.pdf
    email_draft.txt
    email_subject.txt
    analysis.json          ← raw AI analysis for debugging
```

## Implementation Order
1. `.env` + `config.py` + `requirements.txt` (foundation)
2. `screenshotter.py` (Playwright screenshots — testable standalone)
3. `analyzer.py` (AI vision — testable with any screenshot)
4. `annotator.py` (Pillow drawing — testable with analyzer output)
5. `pdf_generator.py` (ReportLab — testable with annotated images)
6. `email_drafter.py` (template — simple)
7. `main.py` (wire everything together)
8. Test end-to-end with a real URL
