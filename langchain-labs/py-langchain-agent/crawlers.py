import asyncio
from typing import Literal, TypedDict, Protocol

from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, BrowserConfig, LLMContentFilter, LLMConfig, BM25ContentFilter, \
    PruningContentFilter


ContentFilter = Literal["llm", "bm25", "prune"]

class LLMSettings(TypedDict):
    provider: str
    api_token: str

def get_content_filter(content_filter: ContentFilter | None = None, settings: LLMSettings = None):
    if content_filter == "llm":
        if "provider" not in settings or "api_token" not in settings:
            raise TypeError("Invalid or missing argument: provider, api_token")

        return LLMContentFilter(
            llm_config = LLMConfig(
                provider=settings["provider"],
                api_token=settings["api_token"]
            ), #or use environment variable
            instruction="""
            Focus on extracting the core cinema and entertainment content.
            Include:
            - Movie and TV show information
            - Actors, directors, and other key people
            - Reviews, ratings, and recommendations
            - Release dates, trailers, and upcoming releases
            - Relevant entertainment news and announcements
            Exclude:
            - Navigation elements
            - Advertisements
            - Sidebars and unrelated recommendations
            - Footer content
            Format the output as clean markdown with proper code blocks and headers.
            """,
            chunk_token_threshold=4096,  # Adjust based on your needs
            verbose=True
        )
    elif content_filter == "bm25":
        return BM25ContentFilter(
            user_query="extract main content",
            bm25_threshold=1.2,
            language="english"
        )
    elif content_filter == "prune":
        return PruningContentFilter(
            threshold=0.5,
            threshold_type="fixed",  # or "dynamic"
            min_word_threshold=50
        )
    return None

def get_markdown_generator(content_filter: ContentFilter = None, settings: LLMSettings = None):
    return DefaultMarkdownGenerator(
        content_source="fit_html",
        content_filter=get_content_filter(content_filter, settings),
        options={
            "ignore_links": True,
            "escape_html": True,
            "body_width": 80
        }
    )


class Crawler(Protocol):
    def run(self, url: str) -> str:
        """
        Run the crawler in synchronous mode.

        Args:
            url: url to crawl

        Returns:
            A str containing the website crawled in Markdown format.
        """
        pass

    async def arun(self, url: str) -> str:
        """
        Run the crawler in asynchronous mode.

        Args:
            url: url to crawl

        Returns:
            A str containing the website crawled in Markdown format.
        """
        pass

class CrawlHelper:
    def __init__(self, run_config: CrawlerRunConfig = None):
        self.__browser_config = BrowserConfig(headless=True, java_script_enabled=True)
        if run_config is None:
            self.__run_config = CrawlerRunConfig(
                markdown_generator=get_markdown_generator(),
            )
        else:
            self.__run_config = run_config

    def run(self, url: str) -> str:
        async def __run():
            async with AsyncWebCrawler(config=self.__browser_config) as crawler:
                result = await crawler.arun(url, config=self.__run_config)
                if result.success:
                    return result.markdown

                raise ValueError(f"Crawl failed: {result.error_message}")

        return asyncio.run(__run())

    async def arun(self, url: str) -> str:
        async with AsyncWebCrawler(config=self.__browser_config) as crawler:
            result = await crawler.arun(url, config=self.__run_config)
            if result.success:
                return result.markdown

            raise ValueError(f"Crawl failed: {result.error_message}")

class CineplanetCrawlerHelper(CrawlHelper):
    def __init__(self, content_filter: ContentFilter = None, settings: LLMSettings = None):
        js_code = """
        (async () => {
            const selector = ".movies-list--view-more-button";
            const maxClicks = 50;

            for (let i = 0; i < maxClicks; i++) {
                const button = document.querySelector(selector);

                if (!button) break;

                const style = window.getComputedStyle(button);
                const hidden =
                    style.display === "none" ||
                    style.visibility === "hidden" ||
                    button.offsetParent === null;

                if (hidden) break;

                // Capture current content size
                const previousHeight = document.body.scrollHeight;

                button.click();

                // Wait for React/API response
                await new Promise(resolve => setTimeout(resolve, 1500));

                // Wait for DOM to actually grow
                let attempts = 0;

                while (
                    document.body.scrollHeight <= previousHeight &&
                    attempts < 10
                ) {
                    await new Promise(resolve => setTimeout(resolve, 500));
                    attempts++;
                }
            }
        })();
        """

        super().__init__(
            run_config=CrawlerRunConfig(
                markdown_generator=get_markdown_generator(content_filter, settings),
                wait_for="css:.app",
                delay_before_return_html=1.5,
                process_iframes=True,
                js_code=js_code,
                page_timeout=120000,
                scan_full_page=False
            )
        )

class CinemarkCrawlerHelper(CrawlHelper):
    def __init__(self, content_filter: ContentFilter = None, settings: LLMSettings = None):
        super().__init__(
            run_config=CrawlerRunConfig(
                markdown_generator=get_markdown_generator(content_filter, settings),
                delay_before_return_html=3.0,
                process_iframes=True,
                scan_full_page=True
            )
        )

def search_reviews_in_rotten_tomatoes(query: str) -> str:
    url: str = "https://www.rottentomatoes.com/"
    js_code: str = """
    (async () => {
        const selector = ".movies-list--view-more-button";
        const maxClicks = 50;
        
        const button = document.querySelector(selector);
        button.click();
    })();
    """

    crawler = CrawlHelper(
        run_config=CrawlerRunConfig(
            markdown_generator=get_markdown_generator(),
            wait_for="css:#main-page-content",
            delay_before_return_html=2.5,
            process_iframes=True,
            js_code=js_code,
            scan_full_page=True
        )
    )
    return crawler.run(url)

