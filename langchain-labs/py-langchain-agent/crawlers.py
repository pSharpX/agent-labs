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
            "ignore_links": False,
            "escape_html": True,
            "body_width": 80
        }
    )


class CinemaCrawler(Protocol):
    def run(self, url: str, date: str, location: str, format: str, language: str) -> str:
        """
        Run the crawler in synchronous mode.

        Args:
            url: url to crawl

        Returns:
            A str containing the website crawled in Markdown format.
        """
        pass

    async def arun(self, url: str, date: str, location: str, format: str, language: str) -> str:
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
        self.__browser_config = BrowserConfig(headless=False, java_script_enabled=True)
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


def _get_all_movies_js_code():
    js_code = """
    (() => {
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

            button.click();
        }
    })();
    """
    return  js_code

def _get_all_movies_by_location_js_code(city: str):
    collapse_cities = """
    (() => {
        const target = "Ciudad";
        const category = [...document.querySelectorAll(
            "span.Collapsible__trigger"
        )].find(span =>
            span.textContent.trim().includes(target)
        );
        category.click()
    })()
    """

    select_city = f"""
    (() => {{
        const city = "{city}";
        const checkbox = document.querySelector(
            `input[type="checkbox"][name="city"][value="${{city}}"]`
        );
        checkbox.click()
    }})()
    """

    list_films = """
    (() => {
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

            button.click();
        }
    })();
    """
    return  [
        collapse_cities, select_city, list_films
    ]

class CineplanetCrawlerHelper(CinemaCrawler):
    def __init__(self, content_filter: ContentFilter = None, settings: LLMSettings = None):
        self.__content_filter = content_filter
        self.__settings = settings
        self.__browser_config = BrowserConfig(headless=False, java_script_enabled=True)

    def _get_crawler_run_config(self, js_code: str, wait_for: str = "css:.app"):
        return CrawlerRunConfig(
            markdown_generator=get_markdown_generator(self.__content_filter, self.__settings),
            wait_for=wait_for,
            delay_before_return_html=1.5,
            process_iframes=True,
            js_code=js_code,
            page_timeout=10000,
            scan_full_page=False
        )

    def run(self, url: str, date: str, location: str, format: str, language: str) -> str:
        run_config = self._get_crawler_run_config(_get_all_movies_js_code())
        _url: str = url + "/peliculas"
        if location:
            run_config = self._get_crawler_run_config(_get_all_movies_by_location_js_code(location))

        async def __run():
            async with AsyncWebCrawler(config=self.__browser_config) as crawler:
                result = await crawler.arun(_url, config=run_config)
                if result.success:
                    return result.markdown

                raise ValueError(f"Crawl failed: {result.error_message}")

        return asyncio.run(__run())

    async def arun(self, url: str, date: str, location: str, format: str, language: str) -> str:
        run_config = self._get_crawler_run_config(_get_all_movies_js_code())
        _url: str = url + "/peliculas"
        if location:
            run_config = self._get_crawler_run_config(_get_all_movies_by_location_js_code(location))

        async with AsyncWebCrawler(config=self.__browser_config) as crawler:
            result = await crawler.arun(_url, config=run_config)
            if result.success:
                return result.markdown

            raise ValueError(f"Crawl failed: {result.error_message}")

class CinemarkCrawlerHelper(CinemaCrawler):
    def __init__(self, content_filter: ContentFilter = None, settings: LLMSettings = None):
        self.__content_filter = content_filter
        self.__settings = settings
        self.__browser_config = BrowserConfig(headless=False, java_script_enabled=True)

    def _get_crawler_run_config(self, js_code: str = None, wait_for: str = "css:.MuiContainer-root"):
        return CrawlerRunConfig(
            markdown_generator=get_markdown_generator(self.__content_filter, self.__settings),
            wait_for=wait_for,
            delay_before_return_html=1.5,
            js_code=js_code,
            process_iframes=True,
            page_timeout=10000,
            scan_full_page=False
        )

    def run(self, url: str, date: str, location: str, format: str, language: str) -> str:
        run_config = self._get_crawler_run_config()
        _url: str = url + f"/elegir-pelicula?date={date}"

        async def __run():
            async with AsyncWebCrawler(config=self.__browser_config) as crawler:
                result = await crawler.arun(_url, config=run_config)
                if result.success:
                    return result.markdown

                raise ValueError(f"Crawl failed: {result.error_message}")

        return asyncio.run(__run())

    async def arun(self, url: str, date: str, location: str, format: str, language: str) -> str:
        run_config = self._get_crawler_run_config()
        _url: str = url + f"/elegir-pelicula?date={date}"

        async with AsyncWebCrawler(config=self.__browser_config) as crawler:
            result = await crawler.arun(_url, config=run_config)
            if result.success:
                return result.markdown

            raise ValueError(f"Crawl failed: {result.error_message}")

def get_rotten_tomatoes_search_reviews():
    return CrawlerRunConfig(
        flatten_shadow_dom=True,
        markdown_generator=get_markdown_generator(),
        wait_for="css:#search-results",
        delay_before_return_html=2.5,
        process_iframes=True,
        scan_full_page=True
    )

