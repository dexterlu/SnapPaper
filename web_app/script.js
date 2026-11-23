document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const srcText = document.getElementById('srcText');
    const targetText = document.getElementById('targetText');
    const charCount = document.getElementById('charCount');
    const btnClearText = document.getElementById('btnClearText');
    const btnManualTranslate = document.getElementById('btnManualTranslate');
    const btnCopyResult = document.getElementById('btnCopyResult');
    const toggleAutoTranslate = document.getElementById('toggleAutoTranslate');
    const toggleLineBreakOpt = document.getElementById('toggleLineBreakOpt');
    const engineSelect = document.getElementById('engineSelect');
    const currentEngineBadge = document.getElementById('currentEngineBadge');
    
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabPanes = document.querySelectorAll('.tab-pane');

    const dictWord = document.getElementById('dictWord');
    const dictPhonetic = document.getElementById('dictPhonetic');
    const dictMeanings = document.getElementById('dictMeanings');
    const btnSpeak = document.getElementById('btnSpeak');
    const historyList = document.getElementById('historyList');

    const btnToggleFloating = document.getElementById('btnToggleFloating');
    const floatOverlay = document.getElementById('floatOverlay');
    const floatBody = document.getElementById('floatBody');
    const btnFloatClose = document.getElementById('btnFloatClose');
    const btnFloatCopy = document.getElementById('btnFloatCopy');

    let history = [];

    // 1. Text Optimization Logic (PDF Line Break Cleanup)
    function optimizeText(text) {
        if (!toggleLineBreakOpt.checked || !text) return text;

        // Normalize newlines
        let normalized = text.replace(/\r\n/g, '\n').replace(/\r/g, '\n');
        
        // Split by paragraphs (double newlines)
        const paragraphs = normalized.split(/\n\s*\n/);
        const optimized = paragraphs.map(p => {
            let clean = p.trim();
            if (!clean) return '';

            // Remove hyphenation at line breaks: e.g. "commu-\nnication" -> "communication"
            clean = clean.replace(/(\b[a-zA-Z]+)-\n\s*([a-zA-Z]+\b)/g, '$1$2');

            // Join single line breaks
            const lines = clean.split('\n').map(l => l.strip ? l.strip() : l.trim()).filter(Boolean);
            if (lines.length === 0) return '';

            let merged = lines[0];
            for (let i = 1; i < lines.length; i++) {
                const line = lines[i];
                // Check CJK characters
                const isPrevCJK = /[\u4e00-\u9fff]$/.test(merged);
                const isCurrCJK = /^[\u4e00-\u9fff]/.test(line);

                if (isPrevCJK || isCurrCJK) {
                    merged += line;
                } else {
                    merged += ' ' + line;
                }
            }
            return merged.replace(/[ \t]+/g, ' ');
        }).filter(Boolean);

        return optimized.join('\n\n');
    }

    // 2. Translation API (Google Free & MyMemory)
    async function translateText(text) {
        if (!text || !text.strip ? !text.trim() : !text) return;

        switchTab('tabTranslation');
        const engine = engineSelect.value;
        currentEngineBadge.textContent = engine === 'google_free' ? 'Google Free' : 'MyMemory';
        targetText.textContent = 'Translating / 翻譯中...';

        try {
            let translated = '';
            // Auto detect language. Japanese/Korean are checked first since
            // their own Unicode blocks (Hiragana/Katakana, Hangul) don't
            // overlap with Chinese hanzi - otherwise kanji inside Japanese
            // text would be miscounted as Chinese by the CJK check below.
            // Only translate into Chinese for these two (no reverse
            // direction), matching the desktop app's detect_language().
            const hasKana = /[\u3040-\u30ff]/.test(text);
            const hasHangul = /[\uac00-\ud7a3]/.test(text);
            const hasCJK = /[\u4e00-\u9fff]/.test(text);
            const targetLang = (hasKana || hasHangul) ? 'zh-TW' : (hasCJK ? 'en' : 'zh-TW');

            if (engine === 'google_free') {
                const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=${targetLang}&dt=t&q=${encodeURIComponent(text)}`;
                const res = await fetch(url);
                const data = await res.json();
                translated = data[0].map(item => item[0]).join('');
            } else {
                const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(text)}&langpair=auto|${targetLang}`;
                const res = await fetch(url);
                const data = await res.json();
                translated = data.responseData.translatedText;
            }

            targetText.textContent = translated;
            floatBody.textContent = translated;
            addHistory(text, translated);

            // Check dictionary if single word
            if (/^[a-zA-Z0-9\-\']+$/.test(text.trim())) {
                lookupDictionary(text.trim());
            }
        } catch (err) {
            targetText.textContent = `[Translation Failed: ${err.message}]`;
        }
    }

    // 3. Dictionary API Lookup
    async function lookupDictionary(word) {
        try {
            const url = `https://api.dictionaryapi.dev/api/v2/entries/en/${encodeURIComponent(word.toLowerCase())}`;
            const res = await fetch(url);
            if (!res.ok) throw new Error('Not found');

            const data = await res.json();
            const entry = data[0];

            dictWord.textContent = word;
            dictPhonetic.textContent = entry.phonetic || (entry.phonetics && entry.phonetics[0] ? entry.phonetics[0].text : '');

            dictMeanings.innerHTML = '';
            (entry.meanings || []).forEach(m => {
                const part = document.createElement('div');
                part.className = 'part-badge';
                part.textContent = `● [${m.partOfSpeech}]`;
                dictMeanings.appendChild(part);

                (m.definitions || []).slice(0, 2).forEach((d, idx) => {
                    const def = document.createElement('div');
                    def.textContent = `${idx + 1}. ${d.definition}`;
                    dictMeanings.appendChild(def);
                });
            });
        } catch (e) {
            dictWord.textContent = word;
            dictPhonetic.textContent = '';
            dictMeanings.innerHTML = '<p style="color: var(--text-secondary); font-style: italic;">No dictionary entry found.</p>';
        }
    }

    // 4. History Management
    function addHistory(orig, trans) {
        history.unshift({ orig, trans, time: new Date().toLocaleTimeString() });
        if (history.length > 20) history.pop();
        renderHistory();
    }

    function renderHistory() {
        if (history.length === 0) {
            historyList.innerHTML = '<p class="empty-tip">尚無歷史紀錄</p>';
            return;
        }
        historyList.innerHTML = history.map((item, idx) => `
            <div class="history-item" data-idx="${idx}">
                <strong>${item.orig.substring(0, 30)}...</strong>
                <p style="color: var(--text-secondary); font-size: 12px; margin-top: 4px;">➔ ${item.trans.substring(0, 35)}...</p>
            </div>
        `).join('');

        document.querySelectorAll('.history-item').forEach(el => {
            el.addEventListener('click', () => {
                const idx = el.getAttribute('data-idx');
                srcText.value = history[idx].orig;
                targetText.textContent = history[idx].trans;
                switchTab('tabTranslation');
            });
        });
    }

    // 5. Input Listeners & Events
    srcText.addEventListener('input', () => {
        const text = srcText.value;
        charCount.textContent = `${text.length} 字`;
    });

    srcText.addEventListener('paste', (e) => {
        if (!toggleAutoTranslate.checked) return;
        setTimeout(() => {
            const raw = srcText.value;
            const optimized = optimizeText(raw);
            srcText.value = optimized;
            translateText(optimized);
        }, 50);
    });

    btnManualTranslate.addEventListener('click', () => {
        const optimized = optimizeText(srcText.value);
        srcText.value = optimized;
        translateText(optimized);
    });

    btnClearText.addEventListener('click', () => {
        srcText.value = '';
        targetText.textContent = '翻譯結果將立即顯示於此...';
        charCount.textContent = '0 字';
    });

    btnCopyResult.addEventListener('click', () => {
        const text = targetText.textContent;
        if (text && text !== '翻譯結果將立即顯示於此...') {
            navigator.clipboard.writeText(text);
            alert('已複製翻譯結果！');
        }
    });

    // Tab Switching
    function switchTab(tabId) {
        tabBtns.forEach(btn => btn.classList.toggle('active', btn.dataset.tab === tabId));
        tabPanes.forEach(pane => pane.classList.toggle('active', pane.id === tabId));
    }

    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    // Floating Window Toggle
    btnToggleFloating.addEventListener('click', () => floatOverlay.style.display = 'flex');
    btnFloatClose.addEventListener('click', () => floatOverlay.style.display = 'none');
    btnFloatCopy.addEventListener('click', () => {
        navigator.clipboard.writeText(floatBody.textContent);
        alert('已複製懸浮窗翻譯！');
    });

    // TTS Pronunciation
    btnSpeak.addEventListener('click', () => {
        const word = dictWord.textContent;
        if (word && 'speechSynthesis' in window) {
            const utterance = new SpeechSynthesisUtterance(word);
            utterance.lang = 'en-US';
            window.speechSynthesis.speak(utterance);
        }
    });
});
