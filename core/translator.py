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
    GOOGLE_ALT = "google_alt"
    LINGVA = "lingva"
    LIBRETRANSLATE = "libretranslate"

class MultiEngineTranslator:
    """
    Handles translation using multiple free endpoints with automatic failover
    and auto-language detection (EN <-> ZH).
    """

    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    # Public, community-run instances - no API key, but also no uptime
    # guarantee since they're run by volunteers rather than the underlying
    # provider (Google/Argos). If one goes offline permanently, swap the URL
    # here rather than touching the call sites.
    LINGVA_BASE_URL = "https://lingva.ml"
    LIBRETRANSLATE_URL = "https://translate.argosopentech.com/translate"

    # The GTX endpoint is served identically from both hosts. Google's 429s
    # on it are intermittent per request rather than a sustained block (the
    # same request often succeeds moments later), so a second host gives
    # GOOGLE_FREE one more shot before the whole engine counts as failed and
    # goes into its 300s cooldown. Both hosts can 429 at the same moment, so
    # this is not a separate quota - just a cheap extra attempt.
    GOOGLE_GTX_HOSTS = (
        "https://translate.googleapis.com",
        "https://translate.google.com",
    )

    # These free endpoints rate-limit by IP with an HTTP 429, not a documented
    # quota - once one starts 429ing, every request against it fails until the
    # limit window clears. Retrying it on every single translate() call just
    # burns a doomed request before falling through to the next engine, so an
    # engine that just got a 429 is skipped for a cooldown window instead.
    # Keyed by engine name -> monotonic timestamp when it's safe to retry.
    _cooldown_until = {}
    RATE_LIMIT_COOLDOWN_SECONDS = 300
    # Public community-run instances (Lingva, LibreTranslate mirrors) can be
    # offline for hours/days at a time rather than just rate-limiting, and
    # unlike a 429 that failure doesn't self-report a retry window. Without
    # this, a dead instance gets retried - and its own connect/read timeout
    # paid - on every single translate() call, which is worse than not
    # having it in the fallback chain at all. Shorter than the 429 cooldown
    # since a transient outage (server restart) recovers faster than an
    # IP-level rate limit does.
    FAILURE_COOLDOWN_SECONDS = 60
    # A flat 60s still re-pays a dead instance's timeout once a minute
    # forever (MyMemory unreachable behind some networks costs ~12s each
    # time). Consecutive non-429 failures double the cooldown up to this cap,
    # and any success resets it, so a transient blip still recovers within a
    # minute while a permanently dead endpoint fades out of the hot path.
    MAX_FAILURE_COOLDOWN_SECONDS = 1800
    _fail_streak = {}

    # The backups are community instances that are often down outright, and
    # urllib applies the timeout per resolved IP (MyMemory resolves to three,
    # so 8s became a 24s stall) - keep theirs short so a dead backup doesn't
    # dominate the time until the next engine gets a chance.
    BACKUP_TIMEOUT_SECONDS = 4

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
    def _start_cooldown(cls, engine: str, seconds: float, reason: str):
        cls._cooldown_until[engine] = time.monotonic() + seconds
        logger.warning(f"Engine '{engine}' {reason} - skipping it for {seconds:.0f}s")

    @classmethod
    def _record_failure(cls, engine: str, ex: Exception):
        if isinstance(ex, urllib.error.HTTPError) and ex.code == 429:
            # A 429 means the engine is alive, just throttling - don't let it
            # escalate toward the dead-endpoint cap.
            cls._start_cooldown(engine, cls.RATE_LIMIT_COOLDOWN_SECONDS, "rate-limited (429)")
            return
        streak = cls._fail_streak.get(engine, 0) + 1
        cls._fail_streak[engine] = streak
        seconds = min(cls.FAILURE_COOLDOWN_SECONDS * 2 ** (streak - 1), cls.MAX_FAILURE_COOLDOWN_SECONDS)
        cls._start_cooldown(engine, seconds, f"failed {streak}x in a row ({ex})")

    @classmethod
    def _record_success(cls, engine: str):
        cls._fail_streak.pop(engine, None)
        cls._cooldown_until.pop(engine, None)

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

        # Order of engines to try. GOOGLE_ALT and LINGVA both ultimately serve
        # Google's translation data too, but through separate domains/servers
        # with their own rate-limit buckets, so they're worth trying before
        # falling back to the lower-quality, independent engines.
        engines_to_try = [engine]
        all_engines = [
            TranslationEngine.GOOGLE_FREE,
            TranslationEngine.GOOGLE_ALT,
            TranslationEngine.LINGVA,
            TranslationEngine.MYMEMORY,
            TranslationEngine.LIBRETRANSLATE,
        ]
        for e in all_engines:
            if e not in engines_to_try:
                engines_to_try.append(e)

        # Skip engines still in their cooldown window on the first pass.
        available = [e for e in engines_to_try if not cls._in_cooldown(e)]
        cooled = [e for e in engines_to_try if e not in available]
        if cooled:
            logger.debug(f"Deferring engines still in cooldown: {cooled}")

        # Engines skipped for cooldown get one last-resort attempt if every
        # available engine fails - otherwise a single transient failure of
        # the only engine that actually works on this network (the backups
        # being community instances that are often dead) parks it for the
        # whole cooldown window and every translation errors out meanwhile.
        # Fewest consecutive failures first (sorted() is stable, so ties keep
        # chain order): a throttled or once-blipped Google engine gets retried
        # before a backup that has been failing over and over.
        cooled.sort(key=lambda e: cls._fail_streak.get(e, 0))
        errors = []
        for eng in available + cooled:
            try:
                if eng == TranslationEngine.GOOGLE_FREE:
                    result = cls._translate_google_free(text, actual_src, actual_tgt)
                elif eng == TranslationEngine.GOOGLE_ALT:
                    result = cls._translate_google_alt(text, actual_src, actual_tgt)
                elif eng == TranslationEngine.LINGVA:
                    result = cls._translate_lingva(text, actual_src, actual_tgt)
                elif eng == TranslationEngine.MYMEMORY:
                    result = cls._translate_mymemory(text, actual_src, actual_tgt)
                elif eng == TranslationEngine.LIBRETRANSLATE:
                    result = cls._translate_libretranslate(text, actual_src, actual_tgt)
                else:
                    result = cls._translate_google_free(text, actual_src, actual_tgt)

                if result:
                    cls._record_success(eng)
                    return result, actual_src, eng
            except Exception as ex:
                errors.append(f"{eng}: {ex}")
                cls._record_failure(eng, ex)
                logger.warning(f"Engine '{eng}' failed: {ex}. Trying next engine...")

        # Report every engine's failure, not just the last one - the last
        # engine in the chain is usually a dead backup, so its error alone
        # (e.g. "timed out") hides why the primary engines failed.
        detail = "; ".join(errors) if errors else "All free engines failed"
        return f"[Translation Error: {detail}]", actual_src, engine

    @classmethod
    def _translate_google_free(cls, text: str, src: str, tgt: str) -> str:
        """Calls Google Translate GTX free endpoint, trying each host in
        GOOGLE_GTX_HOSTS in turn."""
        query = (
            f"/translate_a/single?"
            f"client=gtx&sl={urllib.parse.quote(src)}&tl={urllib.parse.quote(tgt)}"
            f"&dt=t&q={urllib.parse.quote(text)}"
        )
        last_ex = None
        for host in cls.GOOGLE_GTX_HOSTS:
            req = urllib.request.Request(host + query, headers={"User-Agent": cls.USER_AGENT})
            try:
                with urlopen(req, timeout=8) as response:
                    data = json.loads(response.read().decode('utf-8'))
            except Exception as ex:
                last_ex = ex
                logger.debug(f"google_free host {host} failed: {ex}")
                continue
            # Combine chunked sentence translations
            return "".join([item[0] for item in data[0] if item and item[0]])
        raise last_ex

    @classmethod
    def _translate_google_alt(cls, text: str, src: str, tgt: str) -> str:
        """Calls the same Google Translate data through the Chrome-extension
        endpoint (clients5.google.com) instead of translate.googleapis.com -
        a different domain/server pool, so it's rate-limited separately from
        GOOGLE_FREE even though it returns the same translation quality."""
        url = (
            f"https://clients5.google.com/translate_a/t?"
            f"client=dict-chrome-ex&sl={urllib.parse.quote(src)}&tl={urllib.parse.quote(tgt)}"
            f"&q={urllib.parse.quote(text)}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": cls.USER_AGENT})
        with urlopen(req, timeout=8) as response:
            data = json.loads(response.read().decode('utf-8'))
            # This endpoint replies with either a plain string, or a list of
            # per-sentence chunks - normalize both shapes to one string.
            first = data[0] if isinstance(data, list) and data else data
            if isinstance(first, list):
                return "".join(chunk for chunk in first if isinstance(chunk, str))
            if isinstance(first, str):
                return first
            raise ValueError(f"Unexpected google_alt response shape: {str(data)[:200]}")

    @classmethod
    def _translate_lingva(cls, text: str, src: str, tgt: str) -> str:
        """Calls a public Lingva Translate instance - an open-source,
        ad-free front end that proxies Google Translate through its own
        servers, so it draws from a separate rate-limit bucket than calling
        Google directly."""
        src_code = "auto" if src == "auto" else src
        url = f"{cls.LINGVA_BASE_URL}/api/v1/{urllib.parse.quote(src_code, safe='')}/{urllib.parse.quote(tgt, safe='')}/{urllib.parse.quote(text, safe='')}"
        req = urllib.request.Request(url, headers={"User-Agent": cls.USER_AGENT})
        with urlopen(req, timeout=cls.BACKUP_TIMEOUT_SECONDS) as response:
            data = json.loads(response.read().decode('utf-8'))
            if "translation" not in data:
                raise ValueError("Invalid Lingva response format")
            return data["translation"]

    # LibreTranslate's underlying Argos models only know a bare "zh", not the
    # Simplified/Traditional split this app otherwise uses for Google/MyMemory.
    _LIBRETRANSLATE_LANG_MAP = {"zh-cn": "zh", "zh-tw": "zh"}

    @classmethod
    def _translate_libretranslate(cls, text: str, src: str, tgt: str) -> str:
        """Calls a public LibreTranslate community instance - the only
        engine in the fallback chain that isn't ultimately backed by
        Google's translation data, so it stays usable if Google-derived
        engines are all rate-limited at once."""
        src_code = "auto" if src == "auto" else cls._LIBRETRANSLATE_LANG_MAP.get(src.lower(), src)
        tgt_code = cls._LIBRETRANSLATE_LANG_MAP.get(tgt.lower(), tgt)

        payload = json.dumps({
            "q": text,
            "source": src_code,
            "target": tgt_code,
            "format": "text",
        }).encode("utf-8")
        req = urllib.request.Request(
            cls.LIBRETRANSLATE_URL,
            data=payload,
            headers={"User-Agent": cls.USER_AGENT, "Content-Type": "application/json"},
        )
        with urlopen(req, timeout=cls.BACKUP_TIMEOUT_SECONDS) as response:
            data = json.loads(response.read().decode('utf-8'))
            if "translatedText" not in data:
                raise ValueError(f"Invalid LibreTranslate response format: {data}")
            return data["translatedText"]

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

    # MyMemory's free/anonymous tier (no registered email/API key) hard-caps
    # queries at 500 characters - and instead of an HTTP error, it returns
    # 200 OK with the literal string "QUERY LENGTH LIMIT EXCEEDED. MAX
    # ALLOWED QUERY: 500 CHARS" as the translatedText. Left unchecked, that
    # string gets displayed to the user as if it were a real translation.
    # Long paragraphs copied from a PDF routinely exceed 500 chars, so this
    # has to be handled by chunking before the request, not by reacting to
    # the error after - a few characters of slack below 500 covers any
    # encoding-length edge case.
    MYMEMORY_MAX_CHARS = 480

    @classmethod
    def _translate_mymemory(cls, text: str, src: str, tgt: str) -> str:
        """Calls MyMemory Free Translation API, chunking text over the
        anonymous-tier length cap into multiple requests."""
        # MyMemory expects language pair e.g. en|zh-TW
        src_code = "en" if src == "auto" else src
        langpair = f"{src_code}|{tgt}"

        chunks = cls._split_for_mymemory(text)
        translated_chunks = [cls._translate_mymemory_chunk(chunk, langpair) for chunk in chunks]
        return cls._join_translated_chunks(translated_chunks, tgt)

    @classmethod
    def _translate_mymemory_chunk(cls, text: str, langpair: str) -> str:
        url = f"https://api.mymemory.translated.net/get?q={urllib.parse.quote(text)}&langpair={urllib.parse.quote(langpair)}"
        req = urllib.request.Request(url, headers={"User-Agent": cls.USER_AGENT})
        with urlopen(req, timeout=cls.BACKUP_TIMEOUT_SECONDS) as response:
            res_str = response.read().decode('utf-8')
            data = json.loads(res_str)
            if not (data and "responseData" in data and "translatedText" in data["responseData"]):
                raise ValueError("Invalid MyMemory response format")

            translated = data["responseData"]["translatedText"]
            if "QUERY LENGTH LIMIT EXCEEDED" in translated.upper():
                raise ValueError(f"MyMemory rejected query length: {translated}")
            return translated

    @staticmethod
    def _split_for_mymemory(text: str) -> list:
        """Splits text into pieces under MYMEMORY_MAX_CHARS, preferring to
        break at a paragraph/sentence/word boundary so translation quality
        does not suffer from a word being cut in half."""
        max_len = MultiEngineTranslator.MYMEMORY_MAX_CHARS
        if len(text) <= max_len:
            return [text]

        chunks = []
        remaining = text
        while len(remaining) > max_len:
            window = remaining[:max_len]
            split_at = 0
            for boundary in ('\n\n', '。', '！', '？', '. ', '! ', '? ', '\n', ' '):
                idx = window.rfind(boundary)
                if idx > 0:
                    split_at = idx + len(boundary)
                    break
            if split_at <= 0:
                split_at = max_len  # no natural boundary - hard cut
            chunks.append(remaining[:split_at])
            remaining = remaining[split_at:]
        if remaining:
            chunks.append(remaining)
        return chunks

    @staticmethod
    def _join_translated_chunks(chunks: list, tgt_lang: str) -> str:
        """Chinese doesn't use spaces between sentences/words the way Latin
        scripts do - joining with a space would leave visible gaps that
        don't belong in the output."""
        if tgt_lang.lower().startswith("zh"):
            return "".join(chunks)
        return re.sub(r'[ \t]+', ' ', " ".join(c.strip() for c in chunks))
