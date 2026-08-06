import re
import urllib.request
import urllib.parse
import json
import logging
from typing import Dict, Any, Optional

from core.http import urlopen
from core.translator import MultiEngineTranslator

logger = logging.getLogger("SnapPaper.Dictionary")

_CJK_RE = re.compile(r'[一-鿿]')

class FreeDictionary:
    """
    Fetches rich word definitions, phonetics, parts of speech, and sample sentences
    using free open APIs. Also attaches an English<->Chinese bilingual block on
    top, so both an English headword and a Chinese word can be looked up.
    """

    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"

    @classmethod
    def lookup(cls, word: str) -> Optional[Dict[str, Any]]:
        """
        Looks up a word's English definition/phonetics, plus a Chinese
        bilingual meanings block. If given a Chinese word, first translates
        it to an English headword (Google's free bilingual-dictionary data
        only exists for English source words) and looks that up instead.
        Returns a dict structure or None if not found/error.
        """
        source_word = word.strip()
        if not source_word:
            return None

        headword = source_word
        if _CJK_RE.search(source_word):
            translated, _, _ = MultiEngineTranslator.translate(source_word, tgt_lang="en")
            if translated and not translated.startswith("[Translation Error"):
                # A Chinese word can translate to a short phrase - dictionaryapi.dev
                # only resolves single words, so take the first token as the headword.
                headword = translated.strip().split()[0].strip(".,;:!?") if translated.strip() else source_word

        word_clean = headword.strip().lower()
        if not word_clean:
            return None

        entry_data = cls._fetch_entry(word_clean)
        if not entry_data:
            return None

        zh_meanings = []
        try:
            zh_meanings = MultiEngineTranslator.fetch_bilingual_dictionary(word_clean)
        except Exception as e:
            logger.debug(f"Bilingual dictionary lookup failed for '{word_clean}': {e}")

        entry_data['zh_meanings'] = zh_meanings
        entry_data['source_word'] = source_word if word_clean != source_word.lower() else ""
        return entry_data

    @classmethod
    def _fetch_entry(cls, word_clean: str) -> Optional[Dict[str, Any]]:
        """Fetches the English definition/phonetic entry for an English headword."""
        url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{urllib.parse.quote(word_clean)}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": cls.USER_AGENT})
            with urlopen(req, timeout=6) as response:
                data = json.loads(response.read().decode('utf-8'))
                if not data or not isinstance(data, list):
                    return None

                entry = data[0]
                phonetic = entry.get('phonetic', '')
                audio_url = ""

                # Try to extract audio from phonetics list
                for p in entry.get('phonetics', []):
                    if not phonetic and p.get('text'):
                        phonetic = p.get('text')
                    if p.get('audio'):
                        audio_url = p.get('audio')
                        break

                meanings_formatted = []
                for m in entry.get('meanings', []):
                    part = m.get('partOfSpeech', 'def')
                    definitions = []
                    for d in m.get('definitions', [])[:3]: # top 3 definitions
                        definition_text = d.get('definition', '')
                        example_text = d.get('example', '')
                        definitions.append({
                            'definition': definition_text,
                            'example': example_text
                        })
                    meanings_formatted.append({
                        'partOfSpeech': part,
                        'definitions': definitions
                    })

                return {
                    'word': word_clean,
                    'phonetic': phonetic,
                    'audio_url': audio_url,
                    'meanings': meanings_formatted
                }
        except Exception as e:
            logger.debug(f"Dictionary lookup failed for '{word_clean}': {e}")
            return None
