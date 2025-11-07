"""
Services for reading and writing news/posts from markdown files
"""
import os
import re
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
from models import NewsItem, Post, NewsDate

# Paths relative to backend directory
DATA_DIR = Path(__file__).parent.parent / "data"
NEWS_DIR = DATA_DIR / "news"
POSTS_LONG_DIR = DATA_DIR / "posts" / "long"
POSTS_SHORT_DIR = DATA_DIR / "posts" / "short"

class FileService:
    """Service for reading/writing markdown files"""

    @staticmethod
    def get_available_news_dates() -> List[NewsDate]:
        """Get list of dates with available news"""
        if not NEWS_DIR.exists():
            return []

        dates = []
        for file in sorted(NEWS_DIR.glob("*.md"), reverse=True):
            date_str = file.stem
            news_items = FileService.parse_news_file(date_str)
            themes = list(set(item.theme for item in news_items))
            dates.append(NewsDate(
                date=date_str,
                count=len(news_items),
                themes=themes
            ))
        return dates

    @staticmethod
    def parse_news_file(date: str) -> List[NewsItem]:
        """Parse news markdown file for a specific date"""
        file_path = NEWS_DIR / f"{date}.md"
        if not file_path.exists():
            return []

        content = file_path.read_text(encoding="utf-8")
        news_items = []

        # Split by theme sections (## Тема: ...)
        theme_sections = re.split(r'\n## Тема: (.+?)\n', content)[1:]

        for i in range(0, len(theme_sections), 2):
            theme = theme_sections[i].strip()
            theme_content = theme_sections[i + 1]

            # Split by news items (### Новость ...)
            news_blocks = re.split(r'\n### Новость \d+\n', theme_content)[1:]

            for block in news_blocks:
                try:
                    news_item = FileService._parse_news_block(block, theme)
                    if news_item:
                        news_items.append(news_item)
                except Exception as e:
                    print(f"Error parsing news block: {e}")
                    continue

        return news_items

    @staticmethod
    def _parse_news_block(block: str, theme: str) -> Optional[NewsItem]:
        """Parse individual news block"""
        lines = block.strip().split('\n')

        title = ""
        source = ""
        url = ""
        published_at = ""
        relevance = 0.0
        summary = ""
        content = ""
        facts = []

        current_section = None

        for line in lines:
            line = line.strip()

            if line.startswith("- **Название:**"):
                title = line.replace("- **Название:**", "").strip()
            elif line.startswith("- **Источник:**"):
                source = line.replace("- **Источник:**", "").strip()
            elif line.startswith("- **URL:**"):
                url = line.replace("- **URL:**", "").strip()
            elif line.startswith("- **Опубликовано:**"):
                published_at = line.replace("- **Опубликовано:**", "").strip()
            elif line.startswith("- **Релевантность:**"):
                rel_str = line.replace("- **Релевантность:**", "").strip().replace("%", "")
                try:
                    relevance = float(rel_str) / 100.0
                except:
                    relevance = 0.0
            elif line == "**Резюме:**":
                current_section = "summary"
            elif line == "**Полный текст:**":
                current_section = "content"
            elif line == "**Ключевые факты:**":
                current_section = "facts"
            elif line.startswith("- ") and current_section == "facts":
                facts.append(line[2:].strip())
            elif current_section == "summary" and line and not line.startswith("**"):
                summary += line + " "
            elif current_section == "content" and line and not line.startswith("**"):
                content += line + "\n"

        if not title or not url:
            return None

        return NewsItem(
            title=title,
            source=source,
            url=url,
            published_at=published_at,
            relevance=relevance,
            summary=summary.strip(),
            content=content.strip(),
            facts=facts,
            theme=theme
        )

    @staticmethod
    def update_news_file(date: str, updated_items: List[NewsItem]) -> bool:
        """Update news file with modified items"""
        file_path = NEWS_DIR / f"{date}.md"

        # Group by theme
        themes_dict: Dict[str, List[NewsItem]] = {}
        for item in updated_items:
            if item.theme not in themes_dict:
                themes_dict[item.theme] = []
            themes_dict[item.theme].append(item)

        # Build markdown content
        content = f"# Новости за {date}\n\n"

        for theme, items in themes_dict.items():
            content += f"## Тема: {theme}\n\n"

            for idx, item in enumerate(items, 1):
                content += f"### Новость {idx}\n"
                content += f"- **Название:** {item.title}\n"
                content += f"- **Источник:** {item.source}\n"
                content += f"- **URL:** {item.url}\n"
                content += f"- **Опубликовано:** {item.published_at}\n"
                content += f"- **Релевантность:** {int(item.relevance * 100)}%\n\n"
                content += f"**Резюме:** {item.summary}\n\n"
                content += f"**Полный текст:**\n{item.content}\n\n"

                if item.facts:
                    content += "**Ключевые факты:**\n"
                    for fact in item.facts:
                        content += f"- {fact}\n"
                    content += "\n"

                content += "---\n\n"

        file_path.write_text(content, encoding="utf-8")
        return True

    @staticmethod
    def parse_posts_file(post_type: str, date: str) -> List[Post]:
        """Parse posts markdown file"""
        if post_type == "long":
            file_path = POSTS_LONG_DIR / f"{date}.md"
        else:
            file_path = POSTS_SHORT_DIR / f"{date}.md"

        if not file_path.exists():
            return []

        content = file_path.read_text(encoding="utf-8")
        posts = []

        # Split by post sections (## Тема: ...)
        post_sections = re.split(r'\n## Тема: (.+?)\n', content)[1:]

        for i in range(0, len(post_sections), 2):
            theme = post_sections[i].strip()
            post_content = post_sections[i + 1].strip()

            # Extract content and hashtags
            lines = post_content.split('\n')
            text_lines = []
            hashtags = []

            for line in lines:
                line = line.strip()
                if line.startswith('#'):
                    # Extract hashtags from line
                    tags = re.findall(r'#\w+', line)
                    hashtags.extend(tags)
                elif line:
                    text_lines.append(line)

            posts.append(Post(
                theme=theme,
                content='\n'.join(text_lines),
                hashtags=hashtags,
                date=date
            ))

        return posts

    @staticmethod
    def update_posts_file(post_type: str, date: str, updated_posts: List[Post]) -> bool:
        """Update posts file with modified posts"""
        if post_type == "long":
            file_path = POSTS_LONG_DIR / f"{date}.md"
            title = "Длинные посты"
        else:
            file_path = POSTS_SHORT_DIR / f"{date}.md"
            title = "Короткие посты"

        content = f"# {title} за {date}\n\n"

        for post in updated_posts:
            content += f"## Тема: {post.theme}\n\n"
            content += f"{post.content}\n\n"

            if post.hashtags:
                content += f"{' '.join(post.hashtags)}\n\n"

            content += "---\n\n"

        # Ensure directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return True

    @staticmethod
    def get_available_post_dates(post_type: str) -> List[str]:
        """Get list of dates with available posts"""
        if post_type == "long":
            posts_dir = POSTS_LONG_DIR
        else:
            posts_dir = POSTS_SHORT_DIR

        if not posts_dir.exists():
            return []

        dates = [f.stem for f in sorted(posts_dir.glob("*.md"), reverse=True)]
        return dates
