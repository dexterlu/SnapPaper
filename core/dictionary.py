import urllib.request
import urllib.parse
import json
import logging
from typing import Dict, Any, Optional

from core.http import urlopen

logger = logging.getLogger("SnapPaper.Dictionary")

class FreeDictionary:
    """
    Fetches rich word definitions, phonetics, parts of speech, and sample sentences
    using free open APIs.
    """

    USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"

    @classmethod
    def lookup(cls, word: str) -> Optional[Dict[str, Any]]:
        """
        Looks up an English word definition and phonetics.
        Returns a dict structure or None if not found/error.
        """
        word_clean = word.strip().lower()
        if not word_clean:
            return None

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
