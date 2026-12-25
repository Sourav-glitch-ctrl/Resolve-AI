import json
import os

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.app.rag.prompts import (
    fallback_prompt,
    get_style_instruction,
    rag_prompt,
)
from backend.app.services.attachment_service import to_langchain_image_blocks


load_dotenv()


IMAGE_ANALYSIS_NOTE = (
    "\n\nThe user attached screenshot(s). Carefully read any visible error "
    "messages, dialog text, UI states, terminal/console logs, or settings "
    "shown in the image(s) and factor them into your answer."
)


def extract_chunk_text(chunk) -> str:
    if isinstance(chunk, str):
        return chunk
    content = getattr(chunk, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            part if isinstance(part, str) else part.get("text", "")
            for part in content
            if isinstance(part, (str, dict))
        )
    return ""


class ReplyGenerator:

    def __init__(self):

        self.llm = ChatGoogleGenerativeAI(
            model=os.getenv(
                "GEMINI_MODEL",
                "gemini-3.5-flash-lite"
            ),
            max_retries=2,
            timeout=60,
            google_api_key=(
                os.getenv("GOOGLE_API_KEY")
                or os.getenv("GEMINI_API_KEY")
            )
        )

        self.parser = StrOutputParser()
        self.rag_chain = rag_prompt | self.llm | self.parser
        self.fallback_chain = fallback_prompt | self.llm | self.parser

    def _rag_payload(self, query, evidence, response_style):
        return {
            "query": query,
            "evidence": json.dumps(evidence, ensure_ascii=False),
            "style_instruction": get_style_instruction(response_style),
        }

    def _fallback_payload(self, query, response_style):
        return {
            "query": query,
            "style_instruction": get_style_instruction(response_style),
        }

    def _attach_images_to_messages(self, messages, images):
        if not images:
            return messages
        image_blocks = to_langchain_image_blocks(images)
        if not image_blocks:
            return messages

        updated = list(messages)
        last = updated[-1]
        text = last.content if isinstance(last.content, str) else str(last.content)
        updated[-1] = HumanMessage(
            content=[
                {"type": "text", "text": text + IMAGE_ANALYSIS_NOTE},
                *image_blocks,
            ]
        )
        return updated

    def _build_rag_messages(self, query, evidence, response_style, images):
        messages = rag_prompt.format_messages(
            **self._rag_payload(query, evidence, response_style)
        )
        return self._attach_images_to_messages(messages, images)

    def _build_fallback_messages(self, query, response_style, images):
        messages = fallback_prompt.format_messages(
            **self._fallback_payload(query, response_style)
        )
        return self._attach_images_to_messages(messages, images)

    def generate_rag_response(
        self,
        query,
        evidence,
        response_style="balanced",
        images=None,
    ):
        messages = self._build_rag_messages(
            query, evidence, response_style, images
        )
        return self.parser.invoke(self.llm.invoke(messages))

    def generate_fallback_response(
        self,
        query,
        response_style="balanced",
        images=None,
    ):
        messages = self._build_fallback_messages(
            query, response_style, images
        )
        return self.parser.invoke(self.llm.invoke(messages))

    def stream_rag_response(
        self,
        query,
        evidence,
        response_style="balanced",
        images=None,
    ):
        messages = self._build_rag_messages(
            query, evidence, response_style, images
        )
        for chunk in self.llm.stream(messages):
            text = extract_chunk_text(chunk)
            if text:
                yield text

    def stream_fallback_response(
        self,
        query,
        response_style="balanced",
        images=None,
    ):
        messages = self._build_fallback_messages(
            query, response_style, images
        )
        for chunk in self.llm.stream(messages):
            text = extract_chunk_text(chunk)
            if text:
                yield text
