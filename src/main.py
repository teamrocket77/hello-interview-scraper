from bs4 import BeautifulSoup
from selenium import webdriver
import time
from lxml import html
from selenium.webdriver.chrome.options import Options
import json
import requests
import logging
from pathlib import Path

logger = logging.getLogger()
logger.setLevel(logging.INFO)

handler = logging.StreamHandler()
formatter = logging.Formatter(
    "[%(asctime)s] %(levelname)s - %(message)s", datefmt="%H:%M:%S"
)
handler.setFormatter(formatter)
logger.addHandler(handler)

premium_pages = [
    "pages/problem-breakdowns/strava.html",
    "pages/problem-breakdowns/google-docs.html",
    "pages/problem-breakdowns/job-scheduler.html",
    "pages/problem-breakdowns/distributed-cache.html",
    "pages/problem-breakdowns/google-news.html",
    "pages/problem-breakdowns/instagram.html",
    "pages/problem-breakdowns/online-auction.html",
    "pages/problem-breakdowns/payment-system.html",
    "pages/problem-breakdowns/robinhood.html",
    "pages/problem-breakdowns/camelcamelcamel.html",
    "pages/problem-breakdowns/yelp.html",
    "pages/core-concepts/numbers-to-know.html",
    "pages/core-concepts/db-indexing.html",
]

BASE_URL = "https://www.hellointerview.com"
PAGE_FNAME = "page-list.json"
PAGE_FOLDER = "pages/"
MARKDOWN_FOLDER = "markdown/"

# example = "https://www.hellointerview.com/learn/system-design/in-a-hurry/introduction"
headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

session = requests.Session()
session.headers.update(headers)
options = Options()
options.add_argument("--headless")  # Runs without opening a window


def get_selenium(url):
    options = Options()
    driver = webdriver.Chrome(options=options)

    logger.info(f"Opening browser to load JS: {url}")
    driver.get(url)

    # Wait a few seconds for the JavaScript to inject the 'markdown' div
    time.sleep(3)

    page_source = driver.page_source
    driver.quit()
    return page_source


def get(url):
    logger.info("Sending get request to: %s", url)
    return session.get(url, timeout=10)


def get_attr(html, name, xpath):
    elements = html.xpath(xpath)
    logger.info(f"{name} amount of elements: {len(elements)}, xpath: {xpath}")
    return elements


def get_attr_handle_href(html, name, xpath):
    links = []
    children = get_attr(html, name, xpath)
    for count, child in enumerate(children):
        ref = get_attr(child, f"child: {count}", "@href")[0]
        links.append(ref)
    return links


def get_markdown_attr(html, name):
    xpath_query = "//div[@id='markdown']"
    logger.info("Processing Markdown for: %s", name)
    return get_attr(html, name, xpath_query)[0]


def write_markdown(folder, name, data):
    folder_name = f"pages/markdown/{folder}"
    mkdir(folder_name)
    write_file(folder_name, name, data)


def handle_files():
    pages = get_files()
    for page in pages:
        s_page = str(page).strip()
        page_arr = s_page.split("/")
        page_name = page_arr[-1].replace("html", "md")
        folder_name = page_arr[-2]

        if s_page in premium_pages:
            continue
        if not str(page).endswith(".html"):
            continue
        page_data = read_file(page)
        html_data = html.fromstring(page_data)
        try:
            markdown_content = get_markdown_attr(html_data, str(page)).text_content()
        except IndexError:
            logger.exception("Exception occured..")
        else:
            write_markdown(folder_name, page_name, markdown_content)


def get_files():
    path = Path("pages")
    pages = list(path.rglob("*"))
    return pages


def download_page_wrapper():
    pd = json.loads(read_link_data())
    logging.debug(pd)
    download_pages(pd)


def download_pages(page_data):
    for section, section_dict in page_data.items():
        logger.info("Processing %s now", section)
        links = section_dict["links"]
        for ext_link in links:
            url = BASE_URL + ext_link
            folder, title = get_title_folder(ext_link)
            try:
                page_source = get_selenium(url)
            except Exception as e:
                logger.exception(f"Status Code: {e}")
            else:
                logger.info("Saving file")
                write_file(f"pages/{folder}", title + ".html", page_source)


def write_file(folder_name, fname, data):
    logger.info("Creating folder %s", folder_name)
    folder = folder_name + "/"
    mkdir(folder)
    logger.info("Saving file %s", fname)
    with open(f"{folder}{fname}", "w") as f:
        f.write(data)
    logger.info("Done saving file %s", fname)


def get_markdown(soup: BeautifulSoup):
    return soup.find(id="markdown")


def mkdir(name):
    p = Path(f"{name}")
    print(f"attempting to make folder: {p.name}")
    if not p.exists():
        p.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        raise Exception(f"Unable to make Dir: {p.name}")


def read_page_data():
    fname = "./pages/text.html"
    return read_file(fname)


def read_file(fname):
    logger.info("Reading %s", fname)
    with open(fname, "r") as f:
        return f.read()


def read_link_data():
    page_list = "./pages/page-list.json"
    return read_file(page_list)


def parse_into_soup(data: bytes):
    return BeautifulSoup(data, "html.parser")


def get_title_folder(ext: str):
    title = ext.split("/")[-1]
    folder = ext.split("/")[-2]
    logger.info("Title %s: folder: %s", title, folder)
    logging.info(f"Page Title: {title}")
    logging.info(f"Parent Folder: {folder}")
    return folder, title


if __name__ == "__main__":
    handle_files()
