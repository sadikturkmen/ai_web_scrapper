import os
from typing import Sequence

from models.product import Product


class AIConfigurationError(RuntimeError):
    """Raised when the AI client cannot be initialized safely."""


class AIExtractionError(RuntimeError):
    """Raised when AI extraction fails for all prepared chunks."""


class AIProcessor:
    def __init__(self, model_name: str = "gemini-1.5-flash"):
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise AIConfigurationError(
                "GOOGLE_API_KEY is missing. Add it to a local .env file before using AI extraction."
            )

        try:
            from langchain_core.output_parsers import JsonOutputParser
            from langchain_core.prompts import PromptTemplate
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError as exc:
            raise AIConfigurationError(
                "AI dependencies are missing. Run `pip install -r requirements.txt` first."
            ) from exc

        self.parser = JsonOutputParser(pydantic_object=Product)
        self.prompt_template = PromptTemplate(
            template="""
            You are an expert web scraping agent.
            Extract product information from the provided page content.

            USER QUERY: {query}
            PAGE URL: {url}

            PAGE CONTENT:
            {content}

            RULES:
            1. Ignore navigation, footer, cookie banner, and anti-bot text when unrelated.
            2. Return only fields you can infer from the content. Do not invent values.
            3. Return ONLY a JSON object that matches the schema below.

            {format_instructions}
            """,
            input_variables=["query", "url", "content"],
            partial_variables={
                "format_instructions": self.parser.get_format_instructions()
            },
        )
        self.llm = ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=api_key,
            temperature=0,
        )

    def extract_data(
        self, content_chunks: Sequence[str], query: str, url: str
    ) -> Product:
        chunks = [chunk for chunk in content_chunks if chunk.strip()]
        if not chunks:
            raise AIExtractionError("No prepared page content was available for AI extraction.")

        chain = self.prompt_template | self.llm | self.parser
        last_error: Exception | None = None

        for index, chunk in enumerate(chunks, start=1):
            try:
                result = chain.invoke(
                    {
                        "query": query,
                        "url": url,
                        "content": chunk,
                    }
                )
                return Product.model_validate(result)
            except Exception as exc:
                last_error = exc
                continue

        raise AIExtractionError(
            f"AI extraction failed after {len(chunks)} prepared chunk(s): {last_error}"
        )
