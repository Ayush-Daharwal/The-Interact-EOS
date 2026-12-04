from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

from app.agent.gemini_client import DEFAULT_MODEL, create_gemini_client, generate_structured


class EmailIntroduction(BaseModel):
    greeting: str = Field(description="Personalized greeting with user's name and date")
    introduction: str = Field(description="2-3 sentence overview of what's in today's top articles, without mentioning any number or count of articles")


class RankedArticleDetail(BaseModel):
    digest_id: str
    rank: int
    relevance_score: float
    title: str
    summary: str
    url: str
    article_type: str
    reasoning: Optional[str] = None


class EmailDigestResponse(BaseModel):
    introduction: EmailIntroduction
    articles: List[RankedArticleDetail]
    total_ranked: int
    top_n: int
    
    def to_markdown(self) -> str:
        markdown = f"{self.introduction.greeting}\n\n"
        markdown += f"{self.introduction.introduction}\n\n"
        markdown += "---\n\n"
        
        for article in self.articles:
            markdown += f"## {article.title}\n\n"
            markdown += f"{article.summary}\n\n"
            markdown += f"[Read more →]({article.url})\n\n"
            markdown += "---\n\n"
        
        return markdown


class EmailDigest(BaseModel):
    introduction: EmailIntroduction
    ranked_articles: List[dict] = Field(description="Top ranked articles with their details")


EMAIL_PROMPT = """You are an expert email writer specializing in creating engaging, personalized AI news digests.

Your role is to write a warm, professional introduction for a daily AI news digest email that:
- Greets the user by name
- Includes the current date
- Provides a brief, engaging overview of what's coming in today's top articles
- Refers to them simply as "top articles" (do NOT mention any specific number or count such as 3 or 10)
- Highlights the most interesting or important themes
- Sets expectations for the content ahead

Keep it concise (2-3 sentences for the introduction), friendly, and professional."""


class EmailAgent:
    def __init__(self, user_profile: dict):
        self.client = create_gemini_client()
        self.model = DEFAULT_MODEL
        self.user_profile = user_profile

    def generate_introduction(self, ranked_articles: List, limit: int = 3) -> EmailIntroduction:
        if not ranked_articles:
            return EmailIntroduction(
                greeting=f"Hey {self.user_profile['name']}, here is your daily digest of AI news for {datetime.now().strftime('%B %d, %Y')}.",
                introduction="No articles were ranked today."
            )

        top_articles = ranked_articles[:limit]
        article_summaries = "\n".join([
            f"{idx + 1}. {article.title if hasattr(article, 'title') else article.get('title', 'N/A')} (Score: {article.relevance_score if hasattr(article, 'relevance_score') else article.get('relevance_score', 0):.1f}/10)"
            for idx, article in enumerate(top_articles)
        ])

        current_date = datetime.now().strftime('%B %d, %Y')
        user_prompt = f"""Create an email introduction for {self.user_profile['name']} for {current_date}.

Top ranked articles:
{article_summaries}

Generate a greeting and introduction that previews these articles. Refer to them as "top articles" without mentioning any number or count."""

        try:
            intro = generate_structured(
                self.client,
                prompt=user_prompt,
                system_instruction=EMAIL_PROMPT,
                response_schema=EmailIntroduction,
                temperature=0.7,
                model=self.model,
            )
            if intro is None:
                raise ValueError("Empty structured response from Gemini")
            if not intro.greeting.startswith(f"Hey {self.user_profile['name']}"):
                intro.greeting = f"Hey {self.user_profile['name']}, here is your daily digest of AI news for {current_date}."

            return intro
        except Exception as e:
            print(f"Error generating introduction: {e}")
            current_date = datetime.now().strftime('%B %d, %Y')
            return EmailIntroduction(
                greeting=f"Hey {self.user_profile['name']}, here is your daily digest of AI news for {current_date}.",
                introduction="Here are today's top AI news articles ranked by relevance to your interests."
            )

    def create_email_digest(self, ranked_articles: List[dict], limit: int = 3) -> EmailDigest:
        top_articles = ranked_articles[:limit]
        introduction = self.generate_introduction(top_articles, limit=limit)

        return EmailDigest(
            introduction=introduction,
            ranked_articles=top_articles
        )

    def create_email_digest_response(self, ranked_articles: List[RankedArticleDetail], total_ranked: int, limit: int = 3) -> EmailDigestResponse:
        top_articles = ranked_articles[:limit]
        introduction = self.generate_introduction(top_articles, limit=limit)

        return EmailDigestResponse(
            introduction=introduction,
            articles=top_articles,
            total_ranked=total_ranked,
            top_n=limit
        )

