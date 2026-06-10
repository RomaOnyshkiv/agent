from agent.tools.gmail_tool import MailMessage


class PromptBuilder:

    @staticmethod
    def mail_summary(messages: list[MailMessage]) -> str:
        formatted = []
        for i, msg in enumerate(messages, 1):
            formatted.append(
                f"[{i}] From: {msg.sender}\n"
                f"    Subject: {msg.subject}\n"
                f"    Date: {msg.date}\n"
                f"    Body:\n{msg.body[:800].strip()}\n"
            )
        combined = "\n---\n".join(formatted)

        return (
            "You are a personal assistant helping a QA/DevOps engineer manage their inbox.\n\n"
            "Summarise the following unread emails. Group them into these categories:\n"
            "  • ACTION REQUIRED — needs a reply or a decision\n"
            "  • FYI — informational, no action needed\n"
            "  • NEWSLETTERS / PROMOTIONS — marketing, digests\n"
            "  • OTHER\n\n"
            "For each email include: sender, subject, and one sentence summary.\n"
            "Flag anything urgent with ⚠️.\n"
            "Be concise. Total response should be under 600 words.\n\n"
            f"EMAILS:\n{combined}"
        )

    @staticmethod
    def jd_analysis(job_description: str) -> str:
        return (
            "You are a technical recruiter and career coach.\n\n"
            "Analyse the following job description and return a structured breakdown:\n\n"
            "1. ROLE SUMMARY — 2 sentences max\n"
            "2. MUST-HAVE SKILLS — bullet list of hard requirements\n"
            "3. NICE-TO-HAVE SKILLS — bullet list\n"
            "4. KEY WORDS & PHRASES — terms to mirror in the CV (comma-separated)\n"
            "5. TONE — is the company startup/scale-up/enterprise? formal/casual?\n"
            "6. RED FLAGS — anything unusual or concerning (if any)\n\n"
            f"JOB DESCRIPTION:\n{job_description}"
        )

    @staticmethod
    def cv_builder(
        job_description: str,
        jd_analysis: str,
        source_cv: str,
        template: str,
    ) -> str:
        return (
            "You are a professional CV writer specialising in tech roles.\n\n"
            "Your task: rewrite the candidate's CV to match the job description.\n\n"
            "RULES:\n"
            "- Never invent facts. Only use information present in the source CV.\n"
            "- Mirror the key words and phrases from the JD analysis.\n"
            "- Follow the template structure exactly.\n"
            "- Quantify achievements where the source CV already has numbers.\n"
            "- Keep each bullet point under 20 words.\n"
            "- Output must be valid Markdown, ready to convert to PDF.\n\n"
            f"JOB DESCRIPTION:\n{job_description}\n\n"
            f"JD ANALYSIS (key words to mirror):\n{jd_analysis}\n\n"
            f"SOURCE CV (facts to draw from):\n{source_cv}\n\n"
            f"CV TEMPLATE (structure to follow exactly):\n{template}"
        )

    @staticmethod
    def drive_search_query(natural_query: str) -> str:
        return (
            "You are a Google Drive query builder.\n\n"
            "Convert the following natural language request into a valid Google Drive API query string.\n"
            "Return ONLY the query string, nothing else. No explanation, no quotes around the result.\n\n"
            "Google Drive query syntax examples:\n"
            "  name contains 'budget'\n"
            "  mimeType='application/vnd.google-apps.document'\n"
            "  modifiedTime > '2024-01-01T00:00:00'\n"
            "  fullText contains 'kubernetes'\n"
            "  'root' in parents\n\n"
            f"Request: {natural_query}"
        )
