/**
 * LOCAL — Shared App State, Multilingual Voice Agent, Audio & PWA Registration
 * Keeps 100% original UI classes and design tokens untouched.
 */
(function () {
  const KEYS = {
    langLegacy: 'local_lang_te',
    langCode: 'local_lang_code',
    bookmarks: 'local_bookmarks',
    contributed: 'local_contributed_stories',
    duration: 'local_trip_duration',
    chat: 'local_voice_chat_history',
    reviews: 'local_place_reviews',
    reviewStats: 'local_place_review_stats'
  };

  const LANGUAGES = [
    { code: 'en', label: 'English', short: 'EN', speech: 'en-IN', subtitle: 'Ask in Telugu, English, or any language for hidden coastal stories, crafts, and local routes.' },
    { code: 'te', label: 'తెలుగు', short: 'తెలుగు', speech: 'te-IN', subtitle: 'విశాఖపట్నం స్థానిక కథలు, రుచులు మరియు ప్రయాణ మార్గాల కోసం తెలుగు లేదా ఇంగ్లీష్‌లో అడగండి.' },
    { code: 'hi', label: 'हिन्दी', short: 'हिन्दी', speech: 'hi-IN', subtitle: 'विशाखापत्तनम की स्थानीय कहानियों, शिल्प और रास्तों के बारे में अपनी भाषा में पूछें।' },
    { code: 'ta', label: 'தமிழ்', short: 'தமிழ்', speech: 'ta-IN', subtitle: 'விசாகப்பட்டினம் உள்ளூர் கதைகள், கைவினை மற்றும் வழித்தடங்களைக் கேளுங்கள்.' },
    { code: 'kn', label: 'ಕನ್ನಡ', short: 'ಕನ್ನಡ', speech: 'kn-IN', subtitle: 'ವಿಶಾಖಪಟ್ಟಣಂ ಸ್ಥಳೀಯ ಕಥೆಗಳು, ಕಲೆ ಮತ್ತು ಮಾರ್ಗಗಳ ಬಗ್ಗೆ ಕೇಳಿ.' },
    { code: 'ml', label: 'മലയാളം', short: 'മലയാളം', speech: 'ml-IN', subtitle: 'വിശാഖപട്ടണത്തെ പ്രാദേശിക കഥകളും വഴികളും ചോദിക്കാം.' },
    { code: 'bn', label: 'বাংলা', short: 'বাংলা', speech: 'bn-IN', subtitle: 'বিশাখাপত্তনমের স্থানীয় গল্প, শিল্প এবং ভ্রমণপথ সম্পর্কে জিজ্ঞাসা করুন।' },
    { code: 'mr', label: 'मराठी', short: 'मराठी', speech: 'mr-IN', subtitle: 'विशाखापट्टणमच्या स्थानिक कथा, हस्तकला आणि मार्गांबद्दल विचारा.' },
    { code: 'fr', label: 'Français', short: 'FR', speech: 'fr-FR', subtitle: 'Posez vos questions sur les récits locaux, l’artisanat et les itinéraires de Visakhapatnam.' },
    { code: 'es', label: 'Español', short: 'ES', speech: 'es-ES', subtitle: 'Pregunta por historias locales, artesanía y rutas de Visakhapatnam en tu idioma.' },
    { code: 'de', label: 'Deutsch', short: 'DE', speech: 'de-DE', subtitle: 'Fragen Sie nach lokalen Geschichten, Handwerk und Routen in Visakhapatnam.' },
    { code: 'ja', label: '日本語', short: '日本語', speech: 'ja-JP', subtitle: 'ヴィシャーカパトナムの地元の物語、工芸、ルートについて質問してください。' }
  ];

  function safeParse(raw, fallback) {
    try {
      return raw ? JSON.parse(raw) : fallback;
    } catch (_) {
      return fallback;
    }
  }

  function getLangMeta(code) {
    for (let i = 0; i < LANGUAGES.length; i++) {
      if (LANGUAGES[i].code === code) return LANGUAGES[i];
    }
    return LANGUAGES[0];
  }

  function getLangCode() {
    const saved = localStorage.getItem(KEYS.langCode);
    if (saved) return getLangMeta(saved).code;
    return localStorage.getItem(KEYS.langLegacy) === 'true' ? 'te' : 'en';
  }

  function setLangCode(code) {
    const meta = getLangMeta(code);
    localStorage.setItem(KEYS.langCode, meta.code);
    localStorage.setItem(KEYS.langLegacy, meta.code === 'te' ? 'true' : 'false');
    document.dispatchEvent(new CustomEvent('local:langchange', { detail: { code: meta.code, lang: meta, isTe: meta.code === 'te' } }));
  }

  function getLangTe() {
    return getLangCode() === 'te';
  }

  function setLangTe(isTe) {
    setLangCode(isTe ? 'te' : 'en');
  }

  function getBookmarks() {
    const raw = localStorage.getItem(KEYS.bookmarks);
    if (raw === null) {
      return window.LOCAL_DATA.defaultBookmarks.slice();
    }
    return safeParse(raw, window.LOCAL_DATA.defaultBookmarks.slice());
  }

  function setBookmarks(list) {
    localStorage.setItem(KEYS.bookmarks, JSON.stringify(list));
  }

  function isBookmarked(id) {
    return getBookmarks().indexOf(id) !== -1;
  }

  function toggleBookmark(id) {
    const list = getBookmarks();
    const idx = list.indexOf(id);
    let saved = false;
    if (idx === -1) {
      list.unshift(id);
      saved = true;
    } else {
      list.splice(idx, 1);
      saved = false;
    }
    setBookmarks(list);
    return saved;
  }

  function getContributedStories() {
    return safeParse(localStorage.getItem(KEYS.contributed), []);
  }

  function addContributedStory(story) {
    const list = getContributedStories().filter(function (s) { return s.id !== story.id; });
    list.unshift(story);
    localStorage.setItem(KEYS.contributed, JSON.stringify(list));
  }

  async function syncCommunityStories() {
    if (location.protocol !== 'http:' && location.protocol !== 'https:') {
      return getAllStories();
    }
    try {
      const resp = await fetch('./api/stories');
      if (resp.ok) {
        const data = await resp.json();
        const serverStories = Array.isArray(data.stories) ? data.stories : [];
        const localStories = getContributedStories();
        const seen = {};
        const merged = [];
        serverStories.concat(localStories).forEach(function (s) {
          if (s && s.id && !seen[s.id]) {
            seen[s.id] = true;
            merged.push(s);
          }
        });
        localStorage.setItem(KEYS.contributed, JSON.stringify(merged));
        document.dispatchEvent(new CustomEvent('local:storiesupdated', { detail: { stories: getAllStories() } }));
      }
    } catch (_) {
      // Offline — keep cached localStorage stories
    }
    return getAllStories();
  }

  async function submitCommunityStory(story) {
    let savedStory = story;
    if (location.protocol === 'http:' || location.protocol === 'https:') {
      try {
        const resp = await fetch('./api/stories', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ story: story })
        });
        if (resp.ok) {
          const data = await resp.json();
          if (data && data.story) {
            savedStory = data.story;
          }
        }
      } catch (_) {
        // Offline — save locally below
      }
    }
    addContributedStory(savedStory);
    document.dispatchEvent(new CustomEvent('local:storiesupdated', { detail: { stories: getAllStories() } }));
    return savedStory;
  }

  function applyImageWithFallback(imgEl, story) {
    if (!imgEl || !story) return;
    const primary = story.image || story.fallbackImage || './assets/images/yarada-headland.jpg';
    const fallback = story.fallbackImage || './assets/images/yarada-headland.jpg';
    imgEl.loading = 'lazy';
    imgEl.referrerPolicy = 'no-referrer';
    imgEl.onerror = function () {
      if (imgEl.dataset.fallbackApplied === 'true') return;
      imgEl.dataset.fallbackApplied = 'true';
      imgEl.src = fallback;
    };
    imgEl.src = primary;
  }

  function getAllStories() {
    return getContributedStories().concat(window.LOCAL_DATA.stories);
  }

  function getStoryById(id) {
    const all = getAllStories();
    for (let i = 0; i < all.length; i++) {
      if (all[i].id === id) return all[i];
    }
    return window.LOCAL_DATA.stories[0];
  }

  function getTripDuration() {
    const d = localStorage.getItem(KEYS.duration);
    if (d === '2h' || d === '4h' || d === 'full') return d;
    return '4h';
  }

  function setTripDuration(d) {
    if (d === '2h' || d === '4h' || d === 'full') {
      localStorage.setItem(KEYS.duration, d);
    }
  }

  function getChatHistory() {
    return safeParse(sessionStorage.getItem(KEYS.chat), []);
  }

  function saveChatHistory(history) {
    sessionStorage.setItem(KEYS.chat, JSON.stringify(history));
  }

  function getBackLabel(fromFile) {
    const clean = (fromFile || '').split('?')[0].replace(/^\.\//, '');
    if (clean === 'index.html' || clean === '') return 'Explore';
    if (clean === 'local-voices.html') return 'Local Voices';
    if (clean === 'travel-agent.html') return 'Trip Agent';
    if (clean === 'saved.html') return 'Saved';
    if (clean === 'voice-assistant.html') return 'Voice AI';
    return 'Local Voices';
  }

  function sanitizeFrom(rawFrom, fallback) {
    const allowed = [
      'index.html',
      'local-voices.html',
      'travel-agent.html',
      'saved.html',
      'voice-assistant.html',
      'story-detail.html',
      'contributor-recorder.html'
    ];
    const clean = (rawFrom || '').split('?')[0].replace(/^\.\//, '');
    return allowed.indexOf(clean) !== -1 ? clean : fallback;
  }

  function formatTime(sec) {
    const s = Math.max(0, Math.floor(sec));
    const mins = Math.floor(s / 60);
    const rem = s % 60;
    return String(mins).padStart(2, '0') + ':' + String(rem).padStart(2, '0');
  }

  // Speech synthesis helper with best matching language voice
  let currentUtterance = null;

  let activeAudioEl = null;

  function stopSpeaking() {
    if (activeAudioEl) {
      try {
        activeAudioEl.pause();
        activeAudioEl.currentTime = 0;
      } catch (_) {}
      activeAudioEl = null;
    }
    if ('speechSynthesis' in window) {
      try { window.speechSynthesis.cancel(); } catch (_) {}
    }
    currentUtterance = null;
  }

  function _speakBrowserFallback(text, speechLang, onEnd) {
    if (!('speechSynthesis' in window) || !text) {
      if (onEnd) onEnd();
      return false;
    }
    try {
      const utter = new SpeechSynthesisUtterance(text);
      const targetLang = speechLang || getLangMeta(getLangCode()).speech;
      utter.lang = targetLang;
      utter.rate = 1.0;

      const voices = window.speechSynthesis.getVoices ? window.speechSynthesis.getVoices() : [];
      if (voices && voices.length) {
        const prefix = targetLang.split('-')[0].toLowerCase();
        const exact = voices.find(function (v) { return (v.lang || '').toLowerCase() === targetLang.toLowerCase(); });
        const loose = voices.find(function (v) { return (v.lang || '').toLowerCase().indexOf(prefix) === 0; });
        if (exact) utter.voice = exact;
        else if (loose) utter.voice = loose;
      }

      utter.onend = function () {
        currentUtterance = null;
        if (onEnd) onEnd();
      };
      utter.onerror = function () {
        currentUtterance = null;
        if (onEnd) onEnd();
      };
      currentUtterance = utter;
      window.speechSynthesis.speak(utter);
      return true;
    } catch (_) {
      if (onEnd) onEnd();
      return false;
    }
  }

  // Uses Sarvam AI Bulbul TTS (/api/tts) first for natural Telugu & Indian voices,
  // falling back automatically to the browser SpeechSynthesis API.
  function speakText(text, speechLang, onEnd) {
    if (!text) {
      if (onEnd) onEnd();
      return false;
    }
    stopSpeaking();
    const targetLang = speechLang || getLangMeta(getLangCode()).speech;
    const isIndicOrEn = /^(te|hi|ta|kn|ml|bn|mr|en)(-|$)/i.test(targetLang);

    if ((location.protocol === 'http:' || location.protocol === 'https:') && isIndicOrEn) {
      fetch('./api/tts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: text, lang: targetLang })
      })
        .then(function (resp) {
          if (!resp.ok) throw new Error('tts-unavailable');
          return resp.json();
        })
        .then(function (data) {
          if (!data || !data.ok || !data.audioBase64) throw new Error('no-audio');
          const mime = data.mimeType || 'audio/wav';
          const audioObj = new Audio('data:' + mime + ';base64,' + data.audioBase64);
          activeAudioEl = audioObj;
          audioObj.onended = function () {
            activeAudioEl = null;
            if (onEnd) onEnd();
          };
          audioObj.onerror = function () {
            activeAudioEl = null;
            _speakBrowserFallback(text, targetLang, onEnd);
          };
          audioObj.play().catch(function () {
            activeAudioEl = null;
            _speakBrowserFallback(text, targetLang, onEnd);
          });
        })
        .catch(function () {
          _speakBrowserFallback(text, targetLang, onEnd);
        });
      return true;
    }

    return _speakBrowserFallback(text, targetLang, onEnd);
  }

  // Sarvam AI Saaras Speech-to-Text (/api/stt)
  async function transcribeAudioSarvam(audioDataUrl, langCode, mimeType) {
    if (location.protocol !== 'http:' && location.protocol !== 'https:') {
      return { ok: false, configured: false };
    }
    try {
      const resp = await fetch('./api/stt', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          audioDataUrl: audioDataUrl,
          lang: langCode || getLangMeta(getLangCode()).speech,
          mode: 'transcribe',
          mimeType: mimeType || 'audio/webm'
        })
      });
      const data = await resp.json();
      return data || { ok: false };
    } catch (_) {
      return { ok: false, configured: false };
    }
  }

  // Google Maps Routes API v2 (/api/routes)
  async function fetchLiveRoute(durationKey, stopIds, travelMode, stops) {
    if (location.protocol !== 'http:' && location.protocol !== 'https:') {
      return null;
    }
    try {
      const resp = await fetch('./api/routes', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          duration: durationKey || getTripDuration(),
          stopIds: stopIds,
          stops: stops,
          travelMode: travelMode || 'DRIVE'
        })
      });
      if (resp.ok) return await resp.json();
    } catch (_) {}
    return null;
  }

  async function getStackHealth() {
    if (location.protocol !== 'http:' && location.protocol !== 'https:') return null;
    try {
      const resp = await fetch('./api/health');
      if (resp.ok) return await resp.json();
    } catch (_) {}
    return null;
  }

  const translationCache = {};

  async function translateTexts(texts, targetLang, sourceLang) {
    const target = (targetLang || 'te').toLowerCase();
    const list = Array.isArray(texts) ? texts : [String(texts || '')];
    const cacheKey = target + '::' + JSON.stringify(list);
    if (translationCache[cacheKey]) return translationCache[cacheKey];

    if (location.protocol === 'http:' || location.protocol === 'https:') {
      try {
        const resp = await fetch('./api/translate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            texts: list,
            targetLang: target,
            sourceLang: sourceLang || 'auto'
          })
        });
        if (resp.ok) {
          const data = await resp.json();
          if (data && data.ok && Array.isArray(data.translations)) {
            translationCache[cacheKey] = data.translations;
            return data.translations;
          }
        }
      } catch (_) {}
    }
    return list;
  }

  // Audio playback engine:
  // 1) Plays the original recorded audio message when present and language matches originalLang
  // 2) If no recording exists OR user switches to another language (Telugu/English/etc.),
  //    converts & plays via Sarvam AI Bulbul TTS (/api/tts) with browser SpeechSynthesis fallback.
  const audio = {
    currentId: null,
    langCode: null,
    playing: false,
    elapsedSec: 0,
    durationSec: 120,
    rate: 1.0,
    timer: null,
    recordedEl: null,
    onTick: null,
    onEnd: null,

    stop: function () {
      if (this.timer) {
        clearInterval(this.timer);
        this.timer = null;
      }
      if (this.recordedEl) {
        try {
          this.recordedEl.pause();
          this.recordedEl.currentTime = 0;
        } catch (_) {}
        this.recordedEl = null;
      }
      stopSpeaking();
      this.playing = false;
    },

    play: function (story, options) {
      options = options || {};
      const langCode = options.langCode || (options.isTe ? 'te' : 'en');
      const sameStory = this.currentId === story.id && this.langCode === langCode;
      this.stop();

      if (!sameStory) {
        this.currentId = story.id;
        this.langCode = langCode;
        this.elapsedSec = typeof options.startSec === 'number' ? options.startSec : 0;
      }
      this.durationSec = story.durationSec || 120;
      this.rate = options.rate || this.rate || 1.0;
      this.onTick = options.onTick || null;
      this.onEnd = options.onEnd || null;
      this.playing = true;

      const origLang = story.originalLang || 'en';
      const hasRecording = Boolean(story.recordedAudio);
      const useOriginalRecording = hasRecording && (options.preferOriginal !== false) && (langCode === origLang);

      const self = this;
      if (useOriginalRecording) {
        try {
          const recAudio = new Audio(story.recordedAudio);
          recAudio.playbackRate = this.rate;
          this.recordedEl = recAudio;
          recAudio.ontimeupdate = function () {
            if (!self.playing) return;
            const dur = isFinite(recAudio.duration) && recAudio.duration > 0 ? recAudio.duration : self.durationSec;
            self.elapsedSec = recAudio.currentTime;
            if (self.onTick) self.onTick(recAudio.currentTime, dur);
          };
          recAudio.onended = function () {
            self.elapsedSec = 0;
            self.stop();
            if (self.onTick) self.onTick(0, self.durationSec);
            if (self.onEnd) self.onEnd();
          };
          recAudio.onerror = function () {
            self.recordedEl = null;
            self._playTTSFallback(story, langCode, options);
          };
          recAudio.play().catch(function () {
            self.recordedEl = null;
            self._playTTSFallback(story, langCode, options);
          });
          return;
        } catch (_) {
          this.recordedEl = null;
        }
      }

      this._playTTSFallback(story, langCode, options);
    },

    _playTTSFallback: function (story, langCode, options) {
      let text = '';
      if (Array.isArray(options.overrideLines) && options.overrideLines.length) {
        text = options.overrideLines.join(' ');
      } else if (langCode === 'te' && Array.isArray(story.transcriptTe) && story.transcriptTe.length) {
        text = story.transcriptTe.join(' ');
      } else if (Array.isArray(story.transcriptEn) && story.transcriptEn.length) {
        text = story.transcriptEn.join(' ');
      } else {
        text = story.summary || story.title || '';
      }

      const speechMeta = getLangMeta(langCode);
      const speechLang = speechMeta ? speechMeta.speech : (langCode === 'te' ? 'te-IN' : 'en-IN');

      if (text) {
        speakText(text, speechLang, function () {});
      }

      const self = this;
      this.timer = setInterval(function () {
        if (!self.playing) return;
        self.elapsedSec += self.rate * 0.25;
        if (self.elapsedSec >= self.durationSec) {
          self.elapsedSec = 0;
          self.stop();
          if (self.onTick) self.onTick(0, self.durationSec);
          if (self.onEnd) self.onEnd();
          return;
        }
        if (self.onTick) self.onTick(self.elapsedSec, self.durationSec);
      }, 250);
    },

    pause: function () {
      this.stop();
    }
  };

  // Compact multi-language picker attached to existing header pill button (no permanent UI added)
  function attachLanguagePopover(triggerBtn, onSelect) {
    if (!triggerBtn) return;
    let menu = null;

    function closeMenu() {
      if (menu) {
        menu.setAttribute('hidden', '');
        triggerBtn.setAttribute('aria-expanded', 'false');
      }
    }

    function renderItems() {
      if (!menu) return;
      const activeCode = getLangCode();
      menu.innerHTML = '';
      LANGUAGES.forEach(function (lang) {
        const btn = document.createElement('button');
        btn.type = 'button';
        const isActive = lang.code === activeCode;
        btn.className = isActive
          ? 'w-full text-left px-gutter-md py-gutter-xs rounded-sm bg-light-primary text-light-on-primary font-label text-label-md flex items-center justify-between gap-gutter-sm'
          : 'w-full text-left px-gutter-md py-gutter-xs rounded-sm text-light-on-surface font-label text-label-md hover:bg-light-surface-container-low flex items-center justify-between gap-gutter-sm';
        btn.innerHTML = '<span></span><span class="font-mono text-mono-sm opacity-75"></span>';
        btn.firstChild.textContent = lang.label;
        btn.lastChild.textContent = lang.code.toUpperCase();
        btn.addEventListener('click', function (e) {
          e.stopPropagation();
          setLangCode(lang.code);
          if (onSelect) onSelect(lang);
          closeMenu();
        });
        menu.appendChild(btn);
      });
    }

    function ensureMenu() {
      if (menu) return menu;
      menu = document.createElement('div');
      menu.setAttribute('role', 'menu');
      menu.setAttribute('aria-label', 'Select language');
      menu.setAttribute('hidden', '');
      menu.className = 'fixed z-50 w-48 max-h-72 overflow-y-auto rounded-md bg-light-surface-container-lowest border border-light-outline-variant p-gutter-xs flex flex-col gap-gutter-xs shadow-lg';
      document.body.appendChild(menu);
      return menu;
    }

    triggerBtn.setAttribute('aria-haspopup', 'menu');
    triggerBtn.setAttribute('aria-expanded', 'false');

    triggerBtn.addEventListener('click', function (e) {
      e.stopPropagation();
      ensureMenu();
      const isHidden = menu.hasAttribute('hidden');
      if (!isHidden) {
        closeMenu();
        return;
      }
      renderItems();
      const rect = triggerBtn.getBoundingClientRect();
      const top = Math.min(window.innerHeight - 300, rect.bottom + 8);
      const right = Math.max(12, window.innerWidth - rect.right);
      menu.style.top = top + 'px';
      menu.style.right = right + 'px';
      menu.removeAttribute('hidden');
      triggerBtn.setAttribute('aria-expanded', 'true');
    });

    document.addEventListener('click', closeMenu);
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeMenu();
    });
  }

  // Sync header language toggle label & optional subtitle on every page
  function initLangToggle() {
    const toggle = document.getElementById('lang-toggle');
    if (!toggle) return;
    const label = toggle.querySelector('#lang-label') || toggle.querySelector('span:last-child');
    const heroSubtitle = document.getElementById('hero-subtitle');

    function apply(code) {
      const meta = getLangMeta(code);
      if (label) {
        label.textContent = meta.code === 'en' ? 'EN / తెలుగు' : meta.short + ' / EN';
      }
      if (heroSubtitle) {
        heroSubtitle.textContent = meta.subtitle;
      }
    }

    apply(getLangCode());
    attachLanguagePopover(toggle, function (meta) {
      apply(meta.code);
    });
    document.addEventListener('local:langchange', function (e) {
      if (e.detail && e.detail.code) apply(e.detail.code);
    });
  }

  // Offline / static fallback matcher against local stories & curated Visakhapatnam answers
  function replyForQuery(query) {
    const q = (query || '').toLowerCase();
    const list = window.LOCAL_DATA.assistantAnswers;
    for (let i = 0; i < list.length; i++) {
      const item = list[i];
      for (let j = 0; j < item.match.length; j++) {
        if (q.indexOf(item.match[j]) !== -1) {
          return item;
        }
      }
    }
    const meta = getLangMeta(getLangCode());
    return {
      reply: 'For "' + query + '", explore Kurupam Market for heritage, RK Beach Road at 5:30 PM for hot punugulu, and Yarada Headland for coastal stories. Start Back end/serve.py for live verified internet facts.',
      lang: meta.code,
      langLabel: meta.label,
      speechLang: meta.speech,
      localMatches: [],
      webSources: [],
      routeAction: { label: 'Open 4-Hr Route', href: './travel-agent.html?dur=4h', icon: 'route' },
      linkLabel: 'Open 4-Hr Route',
      linkHref: './travel-agent.html?dur=4h',
      linkIcon: 'route',
      mode: 'offline'
    };
  }

  function _computeLocalReviewStats(items) {
    const dist = { '5': 0, '4': 0, '3': 0, '2': 0, '1': 0 };
    let total = 0;
    let sum = 0;
    let rec = 0;
    (items || []).forEach(function (r) {
      const s = Number(r.rating);
      if (s >= 1 && s <= 5) {
        dist[String(s)] += 1;
        total += 1;
        sum += s;
        if (s >= 4) rec += 1;
      }
    });
    return {
      count: total,
      avgRating: total ? Math.round((sum / total) * 10) / 10 : 0,
      recommendPercent: total ? Math.round((rec / total) * 100) : 0,
      distribution: dist
    };
  }

  function getCachedReviewStats() {
    return safeParse(localStorage.getItem(KEYS.reviewStats), {});
  }

  async function fetchAllReviewStats() {
    if (location.protocol === 'http:' || location.protocol === 'https:') {
      try {
        const resp = await fetch('./api/reviews');
        if (resp.ok) {
          const data = await resp.json();
          if (data && data.stats) {
            localStorage.setItem(KEYS.reviewStats, JSON.stringify(data.stats));
            document.dispatchEvent(new CustomEvent('local:reviewsupdated', { detail: data }));
            return data;
          }
        }
      } catch (_) {}
    }
    return { stats: getCachedReviewStats(), overall: { count: 0, avgRating: 0 } };
  }

  async function fetchPlaceReviews(placeId) {
    if (location.protocol === 'http:' || location.protocol === 'https:') {
      try {
        const resp = await fetch('./api/reviews?placeId=' + encodeURIComponent(placeId));
        if (resp.ok) {
          const data = await resp.json();
          if (data && Array.isArray(data.reviews)) {
            const cached = getCachedReviewStats();
            if (data.stats) {
              cached[placeId] = data.stats;
              localStorage.setItem(KEYS.reviewStats, JSON.stringify(cached));
            }
            return data;
          }
        }
      } catch (_) {}
    }
    const localMap = safeParse(localStorage.getItem(KEYS.reviews), {});
    const items = localMap[placeId] || [];
    return { placeId: placeId, reviews: items, stats: _computeLocalReviewStats(items) };
  }

  async function submitPlaceReview(reviewInput) {
    if (location.protocol === 'http:' || location.protocol === 'https:') {
      try {
        const resp = await fetch('./api/reviews', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(reviewInput)
        });
        if (resp.ok) {
          const data = await resp.json();
          const cached = getCachedReviewStats();
          if (data && data.stats) {
            cached[reviewInput.placeId] = Object.assign({ placeName: reviewInput.placeName || reviewInput.placeId }, data.stats);
            localStorage.setItem(KEYS.reviewStats, JSON.stringify(cached));
          }
          document.dispatchEvent(new CustomEvent('local:reviewsupdated', { detail: data }));
          return data;
        }
      } catch (_) {}
    }
    const localMap = safeParse(localStorage.getItem(KEYS.reviews), {});
    const list = localMap[reviewInput.placeId] || [];
    const newRev = {
      id: 'rev-' + Date.now(),
      placeId: reviewInput.placeId,
      placeName: reviewInput.placeName || reviewInput.placeId,
      author: reviewInput.author || 'Traveller',
      rating: Number(reviewInput.rating) || 5,
      comment: reviewInput.comment || '',
      createdAt: new Date().toISOString()
    };
    list.unshift(newRev);
    localMap[reviewInput.placeId] = list;
    localStorage.setItem(KEYS.reviews, JSON.stringify(localMap));
    const stats = _computeLocalReviewStats(list);
    const cached = getCachedReviewStats();
    cached[reviewInput.placeId] = Object.assign({ placeName: newRev.placeName }, stats);
    localStorage.setItem(KEYS.reviewStats, JSON.stringify(cached));
    document.dispatchEvent(new CustomEvent('local:reviewsupdated', { detail: { placeId: newRev.placeId, stats: stats } }));
    return { ok: true, review: newRev, reviews: list, stats: stats };
  }

  // Real app-grounded Voice AI Agent call (POST /api/chat)
  async function askAgent(query, options) {
    options = options || {};
    const langCode = options.lang || getLangCode();
    const meta = getLangMeta(langCode);
    const stories = getAllStories();
    const history = (options.history || getChatHistory()).slice(-4);
    const routes = (window.LOCAL_DATA && window.LOCAL_DATA.routes) || {};
    const stops = (window.LOCAL_DATA && window.LOCAL_DATA.stops) || [];
    const bookmarks = getBookmarks();
    const activeDuration = getTripDuration();

    if (location.protocol === 'http:' || location.protocol === 'https:') {
      try {
        const resp = await fetch('./api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            query: query,
            lang: langCode,
            stories: stories,
            routes: routes,
            stops: stops,
            bookmarks: bookmarks,
            activeDuration: activeDuration,
            reviewsStats: { stats: getCachedReviewStats() },
            history: history
          })
        });
        if (resp.ok) {
          const data = await resp.json();
          if (data && data.reply) {
            if (data.setTripDuration) {
              setTripDuration(data.setTripDuration);
            }
            return data;
          }
        }
      } catch (_) {
        // Fall through to offline fallback
      }
    }

    const fb = replyForQuery(query);
    return {
      reply: fb.reply,
      lang: meta.code,
      langLabel: meta.label,
      speechLang: meta.speech,
      localMatches: fb.localMatches || [],
      webSources: fb.webSources || [],
      routeAction: fb.routeAction || (fb.linkHref ? { label: fb.linkLabel, href: fb.linkHref, icon: fb.linkIcon || 'route' } : null),
      setTripDuration: null,
      mode: fb.mode || 'offline'
    };
  }

  // Register Service Worker for offline & mobile install support
  function initPWA() {
    if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
      window.addEventListener('load', function () {
        navigator.serviceWorker.register('./sw.js').catch(function () {});
      });
    }
  }

  window.LOCAL_APP = {
    LANGUAGES: LANGUAGES,
    getLangMeta: getLangMeta,
    getLangCode: getLangCode,
    setLangCode: setLangCode,
    getLangTe: getLangTe,
    setLangTe: setLangTe,
    attachLanguagePopover: attachLanguagePopover,
    getBookmarks: getBookmarks,
    isBookmarked: isBookmarked,
    toggleBookmark: toggleBookmark,
    getContributedStories: getContributedStories,
    addContributedStory: addContributedStory,
    syncCommunityStories: syncCommunityStories,
    submitCommunityStory: submitCommunityStory,
    applyImageWithFallback: applyImageWithFallback,
    getAllStories: getAllStories,
    getStoryById: getStoryById,
    getTripDuration: getTripDuration,
    setTripDuration: setTripDuration,
    getChatHistory: getChatHistory,
    saveChatHistory: saveChatHistory,
    getBackLabel: getBackLabel,
    sanitizeFrom: sanitizeFrom,
    formatTime: formatTime,
    replyForQuery: replyForQuery,
    askAgent: askAgent,
    speakText: speakText,
    stopSpeaking: stopSpeaking,
    translateTexts: translateTexts,
    transcribeAudioSarvam: transcribeAudioSarvam,
    fetchLiveRoute: fetchLiveRoute,
    getStackHealth: getStackHealth,
    getCachedReviewStats: getCachedReviewStats,
    fetchAllReviewStats: fetchAllReviewStats,
    fetchPlaceReviews: fetchPlaceReviews,
    submitPlaceReview: submitPlaceReview,
    audio: audio
  };

  document.addEventListener('DOMContentLoaded', function () {
    initLangToggle();
    syncCommunityStories();
    fetchAllReviewStats();
    initPWA();
  });
})();
