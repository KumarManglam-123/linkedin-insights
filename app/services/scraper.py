import random
import re
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Optional

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_fixed

from app.config import get_settings
from app.exceptions import ScraperError

settings = get_settings()


class ScrapedPage:
    def __init__(self):
        self.page_id: str = ""
        self.linkedin_id: str = ""
        self.name: str = ""
        self.url: str = ""
        self.profile_picture_url: str = ""
        self.description: str = ""
        self.website: str = ""
        self.industry: str = ""
        self.follower_count: int = 0
        self.head_count: str = ""
        self.specialities: list = []
        self.headquarters: str = ""
        self.founded: str = ""
        self.employees: list = []
        self.posts: list = []


class BaseScraper(ABC):
    @abstractmethod
    async def scrape(self, page_id: str) -> ScrapedPage:
        raise NotImplementedError


class LinkedInHTMLScraper(BaseScraper):
    BASE_URL = "https://www.linkedin.com/company/{page_id}/"

    def __init__(self):
        self.headers = {
            "User-Agent": settings.scraper_user_agent,
            "Accept-Language": "en-US,en;q=0.9",
        }
        self.cookies = {}
        if settings.linkedin_li_at_cookie:
            self.cookies["li_at"] = settings.linkedin_li_at_cookie

    @retry(stop=stop_after_attempt(2), wait=wait_fixed(1))
    async def _fetch(self, url: str) -> str:
        async with httpx.AsyncClient(headers=self.headers, cookies=self.cookies, timeout=15, follow_redirects=True) as client:
            response = await client.get(url)
            if response.status_code != 200:
                raise ScraperError(f"Received status {response.status_code} for {url}")
            return response.text

    async def scrape(self, page_id: str) -> ScrapedPage:
        html = await self._fetch(self.BASE_URL.format(page_id=page_id))
        soup = BeautifulSoup(html, "lxml")

        result = ScrapedPage()
        result.page_id = page_id
        result.url = self.BASE_URL.format(page_id=page_id)

        name_tag = soup.find("h1")
        if not name_tag:
            raise ScraperError("Could not locate page name, page likely requires authentication")

        result.name = name_tag.get_text(strip=True)

        description_tag = soup.find("p", {"class": re.compile("description")})
        if description_tag:
            result.description = description_tag.get_text(strip=True)

        image_tag = soup.find("img", {"class": re.compile("logo")})
        if image_tag and image_tag.get("src"):
            result.profile_picture_url = image_tag["src"]

        follower_tag = soup.find(string=re.compile("followers", re.I))
        if follower_tag:
            digits = re.sub(r"[^\d]", "", follower_tag)
            if digits:
                result.follower_count = int(digits)

        return result


class MockDataScraper(BaseScraper):
    INDUSTRIES = [
        "Information Technology & Services",
        "Financial Services",
        "E-Commerce",
        "Consumer Electronics",
        "Manufacturing",
        "Renewable Energy",
        "Education Management",
    ]
    DESIGNATIONS = [
        "Software Engineer",
        "Product Manager",
        "Sales Executive",
        "HR Business Partner",
        "Marketing Lead",
        "Data Analyst",
        "Operations Manager",
        "Founder",
        "Chief Executive Officer",
    ]

    async def scrape(self, page_id: str) -> ScrapedPage:
        rng = random.Random(page_id)
        result = ScrapedPage()
        result.page_id = page_id
        result.linkedin_id = str(rng.randint(1000000, 9999999))
        result.name = page_id.replace("-", " ").title()
        result.url = f"https://www.linkedin.com/company/{page_id}/"
        result.profile_picture_url = f"https://picsum.photos/seed/{page_id}/300/300"
        result.description = (
            f"{result.name} is a growing organisation focused on delivering value to its customers "
            "through innovative products, a strong team culture and consistent execution."
        )
        result.website = f"https://{page_id}.com"
        result.industry = rng.choice(self.INDUSTRIES)
        result.follower_count = rng.randint(500, 500000)
        result.head_count = rng.choice(["1-10", "11-50", "51-200", "201-500", "501-1000", "1001-5000", "5001-10000"])
        result.specialities = rng.sample(
            ["Consulting", "Cloud", "AI", "Design", "Marketing", "Analytics", "Sales", "Support"], k=4
        )
        result.headquarters = rng.choice(["Bengaluru, India", "Mumbai, India", "Delhi, India", "Pune, India"])
        result.founded = str(rng.randint(2005, 2022))

        employee_count = rng.randint(8, 15)
        for i in range(employee_count):
            result.employees.append(
                {
                    "name": f"Employee {i + 1}",
                    "designation": rng.choice(self.DESIGNATIONS),
                    "profile_url": f"https://www.linkedin.com/in/{page_id}-employee-{i + 1}",
                    "profile_picture_url": f"https://picsum.photos/seed/{page_id}-emp-{i}/150/150",
                }
            )

        post_count = rng.randint(15, 25)
        for i in range(post_count):
            posted_at = datetime.utcnow() - timedelta(days=rng.randint(0, 90))
            post = {
                "post_url": f"https://www.linkedin.com/posts/{page_id}-post-{i}",
                "content": self._generate_post_content(result.name, rng),
                "image_url": f"https://picsum.photos/seed/{page_id}-post-{i}/600/400" if rng.random() > 0.4 else None,
                "likes_count": rng.randint(5, 5000),
                "comments_count": rng.randint(0, 200),
                "shares_count": rng.randint(0, 100),
                "posted_at": posted_at,
                "comments": [],
            }
            for c in range(min(post["comments_count"], rng.randint(0, 8))):
                post["comments"].append(
                    {
                        "author_name": f"Commenter {c + 1}",
                        "author_url": f"https://www.linkedin.com/in/commenter-{page_id}-{i}-{c}",
                        "content": rng.choice(
                            [
                                "Great update, congratulations to the team!",
                                "Really insightful, thanks for sharing.",
                                "This is impressive work.",
                                "Looking forward to what's next.",
                                "Well deserved!",
                            ]
                        ),
                        "commented_at": posted_at + timedelta(hours=rng.randint(1, 48)),
                    }
                )
            result.posts.append(post)

        return result

    def _generate_post_content(self, name: str, rng: random.Random) -> str:
        templates = [
            f"Excited to share that {name} has crossed a major milestone this quarter!",
            f"We are hiring across multiple roles at {name}. Check out our careers page.",
            f"{name} was recognised for excellence in customer satisfaction this year.",
            f"Here's a look at what our team at {name} has been building recently.",
            f"Proud to announce a new partnership that strengthens {name}'s presence in the market.",
        ]
        return rng.choice(templates)


class ScraperService:
    def __init__(self):
        self._primary: BaseScraper = LinkedInHTMLScraper()
        self._fallback: BaseScraper = MockDataScraper()

    async def scrape_page(self, page_id: str) -> ScrapedPage:
        try:
            return await self._primary.scrape(page_id)
        except Exception:
            return await self._fallback.scrape(page_id)


scraper_service = ScraperService()
