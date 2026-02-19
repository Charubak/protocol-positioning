# Protocol Positioning Matrix

A CLI tool for Web3 marketers. Enter your protocol + up to 5 competitors → research is fetched automatically → Groq AI analyses the competitive narrative landscape → a full positioning report is saved as markdown.

## Setup

```bash
cd /Users/charubakchakrabarti/dev/protocol-positioning
python3.12 -m pip install -r requirements.txt --break-system-packages
cp .env.example .env
# edit .env and add your GROQ_API_KEY
```

## Run

```bash
python3.12 main.py
```

## Output

Reports are saved to `reports/positioning_{protocol}_{date}.md` with 7 sections:

1. Executive Summary
2. Competitive Landscape table
3. Positioning Map (ASCII grid)
4. White Space Opportunity
5. Recommended Positioning
6. Key Messages
7. Angles to Avoid

## Data Sources

- **Website** — scraped via httpx + BeautifulSoup
- **News** — Google News RSS
- **TVL** — DeFiLlama API
- **Description** — CoinGecko API
- **Twitter context** — Google News RSS search
