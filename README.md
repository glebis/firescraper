# Firescraper - News Monitoring Agent

> **Part of the [Claude Code Course](https://claude-code.glebkalinin.com)**
>
> This project demonstrates building an automated news monitoring agent using Claude Code.

## Overview

Automated agent that monitors news on specified topics, collects them via Firecrawl API, analyzes through Claude API, and generates social media posts.

**Key Features:**
- ✅ 3-level deduplication (URL → titles → facts)
- ✅ News analysis via Claude API (facts, summary, relevance)
- ✅ Social media post generation (long for LinkedIn/FB/VK, short for X/Threads)
- ✅ Results saved to Markdown files
- ✅ Runs via cron every 24 hours

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│ 1. CONFIG LOADER                                        │
│    - Load config/topics.md                              │
│    - Load .env variables                                │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│ 2. SCRAPER (Firecrawl API)                              │
│    - Search for each theme                              │
│    - Collect news from last 24 hours                    │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│ 3. DEDUPLICATOR (3-level system)                        │
│    Level 1: URL hashes (Set lookup)                     │
│    Level 2: Levenshtein distance on titles (>85%)       │
│    Level 3: Claude extracts facts → comparison          │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│ 4. ANALYZER (Claude API)                                │
│    - Extract key facts                                  │
│    - Assess relevance (0-1)                             │
│    - Generate summary                                   │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│ 5. POST GENERATOR (Claude API)                          │
│    - Long posts (200-300 words)                         │
│    - Short posts (60-140 chars)                         │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│ 6. STORAGE                                              │
│    - Save news to data/news/YYYY-MM-DD.md               │
│    - Save posts to data/posts/long/ and short/          │
└─────────────────────────────────────────────────────────┘
```

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure environment
Create `.env` from `.env.example`:
```
FIRECRAWL_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
```

Get API keys:
- Firecrawl: https://www.firecrawl.dev/
- Anthropic: https://console.anthropic.com/

### 3. Configure topics
Edit `config/topics.md` with your monitoring themes:
```markdown
# AI Agents
- keyword 1
- keyword 2

# Transformers and LLMs
- keyword 3
- keyword 4
```

### 4. Run
```bash
python -m src.main
```

### 5. Set up cron (optional)
Run daily at 8:00 AM:
```bash
0 8 * * * cd /path/to/firescraper && python -m src.main >> logs/cron.log 2>&1
```

## Project Structure

```
firescraper/
├── config/
│   └── topics.md              # Topics configuration
├── src/
│   ├── main.py                # Entry point, orchestration
│   ├── config_loader.py       # Config loading
│   ├── scraper.py             # Firecrawl integration
│   ├── deduplicator.py        # 3-level deduplication
│   ├── analyzer.py            # Claude API analysis
│   ├── post_generator.py      # Post generation
│   ├── storage.py             # Markdown file handling
│   └── utils.py               # Utilities
├── data/
│   ├── news/                  # Collected news (YYYY-MM-DD.md)
│   ├── posts/
│   │   ├── long/              # Long posts for LinkedIn/FB/VK
│   │   └── short/             # Short posts for X/Threads
│   └── cache/                 # Deduplication cache
└── logs/
    └── firescraper.log        # Agent logs
```

## Key Modules

- **config_loader.py** - Loads topics.md and .env configuration
- **scraper.py** - Firecrawl API integration for news collection
- **deduplicator.py** - 3-level deduplication system with caching
- **analyzer.py** - Claude API for fact extraction and relevance scoring
- **post_generator.py** - Claude API for social media post generation
- **storage.py** - Markdown file operations for results
- **utils.py** - Hash functions, similarity calculations, logging

## 3-Level Deduplication

1. **Level 1: URL hashes** - Fast, 100% accuracy via SHA256
2. **Level 2: Titles** - Medium speed, catches republications (Levenshtein >85%)
3. **Level 3: Facts** - Slow, high accuracy via Claude API (>80% fact overlap)

Caches stored in `data/cache/` as JSON files.

## Output Examples

### News (data/news/YYYY-MM-DD.md)
```markdown
# News for 2024-11-06

## Theme: AI Agents

### News 1
- **Title:** Article headline
- **Source:** techcrunch.com
- **URL:** https://...
- **Published:** 2024-11-06 10:30:00 UTC
- **Relevance:** 95%

**Summary:** Brief description...

**Key Facts:**
- Fact 1
- Fact 2
```

### Long Posts (data/posts/long/YYYY-MM-DD.md)
- 200-300 words for LinkedIn, Facebook, VK
- Professional tone with hashtags and questions

### Short Posts (data/posts/short/YYYY-MM-DD.md)
- 60-140 characters for X, Threads
- Engaging tone with hashtags and emojis

## Course Information

This project is part of the **Claude Code Course** by Gleb Kalinin.

👉 Learn more: https://claude-code.glebkalinin.com

## License

MIT
