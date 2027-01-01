"""The research agent: Gemini (brain), CrewAI (manager), Helium (hands)."""
import shutil
from urllib.parse import quote_plus, urlparse, parse_qs

from crewai import Agent, Task, Crew, LLM
from crewai.tools import tool
from helium import set_driver, go_to, find_all, S
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By


def open_browser():
    options = webdriver.ChromeOptions()
    for flag in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage"):
        options.add_argument(flag)
    # Streamlit Cloud installs Chromium; your own computer uses Google Chrome
    if shutil.which("chromium"):
        options.binary_location = shutil.which("chromium")
    driver_path = shutil.which("chromedriver")
    service = Service(driver_path) if driver_path else Service()
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(30)
    set_driver(driver)  # let Helium control this browser
    return driver


@tool("web_research")
def web_research(query: str) -> str:
    """Searches the web and returns text from the top 3 pages."""
    driver = open_browser()
    try:
        go_to("https://html.duckduckgo.com/html/?q=" + quote_plus(query))
        links = []
        for item in find_all(S("a.result__a"))[:3]:
            href = item.web_element.get_attribute("href")
            links.append(parse_qs(urlparse(href).query).get("uddg", [href])[0])

        pages = []
        for url in links:
            try:
                go_to(url)
                text = driver.find_element(By.TAG_NAME, "body").text
                pages.append(f"SOURCE: {url}\n{text[:3000]}")
            except Exception:
                continue  # skip a page that fails to load
        return "\n\n".join(pages) or "No results found. Do not invent facts."
    finally:
        driver.quit()


def run_research(topic: str, depth: str, api_key: str, model: str) -> str:
    researcher = Agent(
        role="Research Assistant",
        goal="Research {topic} and report accurate findings",
        backstory="You are careful and only report what your sources say.",
        tools=[web_research],
        llm=LLM(model=model, api_key=api_key),
        max_iter=5,
        max_rpm=5,
    )
    task = Task(
        description="Research this topic using the web_research tool: {topic}",
        expected_output=(
            f"A {depth} report in Markdown with a summary, key points "
            "and a list of source links. If the search fails, say so."
        ),
        agent=researcher,
    )
    crew = Crew(agents=[researcher], tasks=[task])
    return crew.kickoff(inputs={"topic": topic}).raw
