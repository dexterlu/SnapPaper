import urllib.request
import urllib.parse
import urllib.error
import json
import re
import logging
import time
from typing import Tuple, Optional

from core.http import urlopen

logger = logging.getLogger("SnapPaper.Translator")

class TranslationEngine:
    GOOGLE_FREE = "google_free"
    MYMEMORY = "mymemory"
    BING_FREE = "bing_free"

class MultiEngineTranslator:
    """
    Handles translation using multiple free endpoints with automatic failover
    and auto-language detection (EN <-> ZH).
    """

    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    # These free endpoints rate-limit by IP with an HTTP 429, not a documented
    # quota - once one starts 429ing, every request against it fails until the
    # limit window clears. Retrying it on every single translate() call just
    # burns a doomed request before falling through to the next engine, so an
    # engine that just got a 429 is skipped for a cooldown window instead.
    # Keyed by engine name -> monotonic timestamp when it's safe to retry.
    _cooldown_until = {}
    RATE_LIMIT_COOLDOWN_SECONDS = 300

    @classmethod
    def detect_language(cls, text: str) -> Tuple[str, str]:
        """
        Auto-detect source language and determine default target language.
        Raw character ratios under-count CJK content, since one CJK character
        carries roughly one lexical unit while a Latin word needs several
        characters for the same unit \u2014 so CJK is counted per character and
        Latin per whole word, and compared as a mixed lexical-unit ratio.
        Returns: (src_lang, target_lang) e.g., ('en', 'zh-TW') or ('zh-CN', 'en')
        """
        cleaned = text.strip()

        # Japanese/Korean have their own Unicode blocks (Hiragana/Katakana,
        # Hangul) that don't overlap with Chinese hanzi, so check these first -
        # otherwise kanji inside Japanese text would be miscounted as Chinese
        # by the CJK ratio check below. Only translate into Chinese (no
        # reverse direction) since this app's use case is reading foreign
        # papers, not writing them.
        if re.search(r'[\u3040-\u30ff]', cleaned):
            return 'ja', 'zh-TW'
        if re.search(r'[\uac00-\ud7a3]', cleaned):
            return 'ko', 'zh-TW'

        cjk_count = len(re.findall(r'[\u4e00-\u9fff]', cleaned))
        latin_word_count = len(re.findall(r'[A-Za-z]+', cleaned))
        total_units = cjk_count + latin_word_count

        if total_units == 0:
            return 'auto', 'zh-TW'

        # If CJK units make up > 20% of total lexical units, assume Chinese source -> Translate to English
        if cjk_count / total_units > 0.2:
            return 'zh-CN', 'en'
        else:
            # Assume English source -> Translate to Traditional Chinese
            return 'en', 'zh-TW'

    @classmethod
    def _in_cooldown(cls, engine: str) -> bool:
        return time.monotonic() < cls._cooldown_until.get(engine, 0)

    @classmethod
    def _start_cooldown(cls, engine: str):
        cls._cooldown_until[engine] = time.monotonic() + cls.RATE_LIMIT_COOLDOWN_SECONDS
        logger.warning(f"Engine '{engine}' rate-limited (429) - skipping it for {cls.RATE_LIMIT_COOLDOWN_SECONDS}s")

    @classmethod
    def translate(cls, text: str, src_lang: str = "auto", tgt_lang: str = "auto", engine: str = TranslationEngine.GOOGLE_FREE) -> Tuple[str, str, str]:
        """
        Translates text using specified engine with fallback logic.
        Returns: (translated_text, detected_src, used_engine)
        """
        if not text or not text.strip():
            return "", "", engine

        # Determine auto languages if needed
        auto_src, auto_tgt = cls.detect_language(text)
        actual_src = auto_src if src_lang == "auto" else src_lang
        actual_tgt = auto_tgt if tgt_lang == "auto" else tgt_lang

        # Order of engines to try
        engines_to_try = [engine]
        all_engines = [TranslationEngine.GOOGLE_FREE, TranslationEngine.MYMEMORY]
        for e in all_engines:
            if e not in engines_to_try:
                engines_to_try.append(e)

        # Skip engines still in their post-429 cooldown window - but if that
        # would skip everything, try them anyway rather than giving up
        # outright (the cooldown might be stale, e.g. the IP-level block
        # cleared early).
        available = [e for e in engines_to_try if not cls._in_cooldown(e)]
        if not available:
            available = engines_to_try
        elif len(available) < len(engines_to_try):
            skipped = [e for e in engines_to_try if e not in available]
            logger.debug(f"Skipping engines still in cooldown: {skipped}")

        last_error = ""
        for eng in available:
            try:
                if eng == TranslationEngine.GOOGLE_FREE:
                    result = cls._translate_google_free(text, actual_src, actual_tgt)
                elif eng == TranslationEngine.MYMEMORY:
                    result = cls._translate_mymemory(text, actual_src, actual_tgt)
                else:
                    result = cls._translate_google_free(text, actual_src, actual_tgt)

                if result:
                    return result, actual_src, eng
            except Exception as ex:
                last_error = str(ex)
                if isinstance(ex, urllib.error.HTTPError) and ex.code == 429:
                    cls._start_cooldown(eng)
                logger.warning(f"Engine '{eng}' failed: {ex}. Trying next engine...")

        return f"[Translation Error: {last_error or 'All free engines failed'}]", actual_src, engine

    @classmethod
    def _translate_google_free(cls, text: str, src: str, tgt: str) -> str:
        """Calls Google Translate GTX free endpoint."""
        url = (
            f"https://translate.googleapis.com/translate_a/single?"
            f"client=gtx&sl={urllib.parse.quote(src)}&tl={urllib.parse.quote(tgt)}"
            f"&dt=t&q={urllib.parse.quote(text)}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": cls.USER_AGENT})
        with urlopen(req, timeout=8) as response:
            res_str = response.read().decode('utf-8')
            data = json.loads(res_str)
            # Combine chunked sentence translations
            translated = "".join([item[0] for item in data[0] if item and item[0]])
            return translated

    @classmethod
    def fetch_bilingual_dictionary(cls, word: str, target_lang: str = "zh-TW") -> list:
        """
        Fetches part-of-speech-grouped translations for a single English word
        from Google's free endpoint (the same "dt=bd" data translate.google.com
        shows as its dictionary box). Only populated when the source is
        English - Google's free endpoint returns nothing for other sources.
        Returns: [{"pos": "verb", "words": ["發展", "開發", ...]}, ...]
        """
        url = (
            f"https://translate.googleapis.com/translate_a/single?"
            f"client=gtx&sl=en&tl={urllib.parse.quote(target_lang)}"
            f"&dt=bd&q={urllib.parse.quote(word)}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": cls.USER_AGENT})
        with urlopen(req, timeout=8) as response:
            data = json.loads(response.read().decode('utf-8'))

        bd_block = data[1] if len(data) > 1 else None
        if not bd_block:
            return []

        groups = []
        for entry in bd_block:
            if not entry or len(entry) < 2:
                continue
            pos, words = entry[0], entry[1]
            if pos and words:
                groups.append({"pos": pos, "words": list(words)[:8]})
        return groups

    @classmethod
    def _translate_mymemory(cls, text: str, src: str, tgt: str) -> str:
        """Calls MyMemory Free Translation API."""
        # MyMemory expects language pair e.g. en|zh-TW
        src_code = "en" if src == "auto" else src
        langpair = f"{src_code}|{tgt}"
        url = f"https://api.mymemory.translated.net/get?q={urllib.parse.quote(text)}&langpair={urllib.parse.quote(langpair)}"
        req = urllib.request.Request(url, headers={"User-Agent": cls.USER_AGENT})
        with urlopen(req, timeout=8) as response:
            res_str = response.read().decode('utf-8')
            data = json.loads(res_str)
            if data and "responseData" in data and "translatedText" in data["responseData"]:
                return data["responseData"]["translatedText"]
            raise ValueError("Invalid MyMemory response format")
