from app.config import get_settings
from app.models.page import Page

settings = get_settings()


class AISummaryService:
    def __init__(self):
        self._client = None
        if settings.ai_enabled:
            from openai import OpenAI

            self._client = OpenAI(api_key=settings.openai_api_key)

    async def generate_summary(self, page: Page) -> str:
        if not self._client:
            return self._fallback_summary(page)

        prompt = self._build_prompt(page)
        try:
            response = self._client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {
                        "role": "system",
                        "content": "You summarize LinkedIn company pages for a business analyst audience in 4-5 crisp sentences.",
                    },
                    {"role": "user", "content": prompt},
                ],
                max_tokens=300,
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return self._fallback_summary(page)

    def _build_prompt(self, page: Page) -> str:
        employees_sample = ", ".join(e.designation for e in page.employees[:5] if e.designation)
        return (
            f"Page name: {page.name}\n"
            f"Industry: {page.industry}\n"
            f"Followers: {page.follower_count}\n"
            f"Head count: {page.head_count}\n"
            f"Description: {page.description}\n"
            f"Sample employee roles: {employees_sample}\n"
            f"Recent posts count: {len(page.posts)}\n\n"
            "Summarize what this company does, the scale and type of its audience/followers, "
            "and what kind of content it typically posts."
        )

    def _fallback_summary(self, page: Page) -> str:
        parts = [f"{page.name} operates in the {page.industry or 'general'} space"]
        if page.follower_count:
            parts.append(f"with a following of roughly {page.follower_count:,} people on LinkedIn")
        if page.head_count:
            parts.append(f"and an estimated headcount of {page.head_count}")
        summary = " ".join(parts) + "."
        if page.posts:
            summary += f" The page has {len(page.posts)} recent posts tracked in our system."
        return summary


ai_summary_service = AISummaryService()
