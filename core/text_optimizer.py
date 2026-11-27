import re

class TextOptimizer:
    """
    Optimizes text copied to clipboard by removing unwanted PDF line breaks,
    fixing hyphenated words at line endings, and joining broken sentences.
    """

    _CJK_CHAR = re.compile(r'[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]')
    _LIST_ITEM = re.compile(r'^(\d+[\.\)]|\[\d+\]|[\•\*\-\+])\s')

    @staticmethod
    def is_single_word(text: str) -> bool:
        """Check if the given text is a single word (useful for triggering dictionary lookup)."""
        cleaned = text.strip()
        if not cleaned:
            return False
        # Match single word without spaces, allows hyphens inside
        return bool(re.match(r'^[a-zA-Z0-9\-\'\u4e00-\u9fff]+$', cleaned))

    @classmethod
    def optimize(cls, text: str, enable_line_break_optimization: bool = True) -> str:
        """
        Main optimization pipeline.
        :param text: Raw text copied from clipboard.
        :param enable_line_break_optimization: Whether to remove line breaks inside paragraphs.
        :return: Optimized clean text ready for translation.
        """
        if not text:
            return ""

        # Normalize line endings
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        if not enable_line_break_optimization:
            return text.strip()

        # Split text into paragraphs based on double (or more) newlines
        paragraphs = re.split(r'\n\s*\n', text)
        optimized_paragraphs = []

        for p in paragraphs:
            p = p.strip()
            if not p:
                continue

            # 0. Clean common PDF ligature and inline citation spacing artifacts
            p = p.replace('ﬁ', 'fi').replace('ﬂ', 'fl')

            # 1. Fix hyphenation at line breaks: e.g. "com- \n munication" or "com-\nmunication" -> "communication"
            p = re.sub(r'(\b[a-zA-Z]+)-\s*\n\s*([a-zA-Z]+\b)', r'\1\2', p)

            # 2. Join lines within paragraph
            lines = [line.strip() for line in p.split('\n') if line.strip()]
            if not lines:
                continue

            # Accumulate pieces in a list and track only the last character,
            # instead of re-scanning/re-copying the whole merged string for
            # every line - a large PDF copy with hard line wraps and no blank
            # lines is one huge "paragraph", which made this quadratic and
            # froze the UI thread for seconds (12s at 1MB).
            parts = [lines[0]]
            last_char = lines[0][-1]
            for line in lines[1:]:
                # Check list items or numbered headers (keep newlines for bullet points/numbers like 1., (1), [1], •, -, +)
                if cls._LIST_ITEM.match(line):
                    parts.append('\n')
                    parts.append(line)
                    last_char = line[-1]
                    continue

                # Check if previous line ends with CJK or current starts with CJK
                if cls._CJK_CHAR.match(last_char) or cls._CJK_CHAR.match(line[0]):
                    parts.append(line)
                else:
                    parts.append(' ')
                    parts.append(line)
                last_char = line[-1]
            merged = ''.join(parts)

            # 3. Clean multiple spaces inside merged text
            merged = re.sub(r'[ \t]+', ' ', merged)
            optimized_paragraphs.append(merged)

        return '\n\n'.join(optimized_paragraphs)

