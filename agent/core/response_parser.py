import re
from dataclasses import dataclass


@dataclass
class JDAnalysis:
    role_summary: str
    must_have: list[str]
    nice_to_have: list[str]
    keywords: list[str]
    tone: str
    red_flags: list[str]
    raw: str


class ResponseParser:
    @staticmethod
    def extract_plain_text(response_text: str) -> str:
        return response_text.strip()

    @staticmethod
    def parse_jd_analysis(response_text: str) -> JDAnalysis:
        text = response_text.strip()

        def extract_section(header_pattern: str) -> str:
            match = re.search(
                rf"{header_pattern}[^\n]*\n(.*?)(?=\n\d+\.\s|\Z)",
                text,
                re.DOTALL | re.IGNORECASE,
            )
            return match.group(1).strip() if match else ""

        def to_bullets(section_text: str) -> list[str]:
            lines = section_text.splitlines()
            items = []
            for line in lines:
                line = re.sub(r"^[\s\-\*\•]+", "", line).strip()
                if line:
                    items.append(line)
            return items

        role_summary = extract_section(r"1\.\s*ROLE SUMMARY")
        must_have_text = extract_section(r"2\.\s*MUST.HAVE SKILLS")
        nice_text = extract_section(r"3\.\s*NICE.TO.HAVE SKILLS")
        keywords_text = extract_section(r"4\.\s*KEY WORDS")
        tone_text = extract_section(r"5\.\s*TONE")
        red_flags_text = extract_section(r"6\.\s*RED FLAGS")

        keywords = [
            k.strip()
            for k in re.split(r"[,\n]", keywords_text)
            if k.strip()
        ]

        return JDAnalysis(
            role_summary=role_summary,
            must_have=to_bullets(must_have_text),
            nice_to_have=to_bullets(nice_text),
            keywords=keywords,
            tone=tone_text,
            red_flags=to_bullets(red_flags_text),
            raw=text,
        )
