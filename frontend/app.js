(() => {
  // When served directly by FastAPI (http://127.0.0.1:8000/), use same-origin "".
  // When opened via file:// or another static dev server, point to the Python API port.
  const API_BASE =
    window.location.protocol === "file:" || !window.location.host
      ? "http://127.0.0.1:8000"
      : "";

  const STORAGE_KEY = "accounting_ai_conversation_id";
  const LANG_STORAGE_KEY = "accounting_ai_language";
  const MAX_TEXTAREA_HEIGHT = 180;

  const ARABIC_RE = /[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]/g;
  const LATIN_RE = /[A-Za-z]/g;

  const UI_TEXT = {
    en: {
      send: "Send",
      thinking: "Thinking...",
      you: "You",
      assistant: "Assistant",
      accountingAssistant: "Accounting Assistant",
      clarification: "Clarification Needed",
      system: "System",
      error: "Error",
      networkError: "Network Error",
      processing: "Processing your accounting request...",
      fallbackClarification: "Could you clarify your request?",
      noAnswer: "No answer returned.",
      newChat: "Started a new conversation. Ask any accounting question.",
      cacheCleared: (ver) => `Accounting cache cleared (cache version: ${ver ?? "updated"}).`,
      cacheFailed: "Failed to clear cache.",
      requestFailed: (status) => `Request failed with HTTP ${status}`,
      unreachable: (msg) => `Could not reach Python API: ${msg}`,
      metrics: "Metrics",
      period: "Period",
      to: "to",
      intent: "Intent",
      source: "Source",
      connected: (name) => `Connected (${name || ".NET API"})`,
      pythonOnly: "Python OK (.NET unavailable)",
      offline: "API Offline",
    },
    ar: {
      send: "إرسال",
      thinking: "جاري التفكير...",
      you: "أنت",
      assistant: "المساعد",
      accountingAssistant: "المساعد المحاسبي",
      clarification: "مطلوب توضيح",
      system: "النظام",
      error: "خطأ",
      networkError: "خطأ في الشبكة",
      processing: "جاري معالجة طلبك المحاسبي...",
      fallbackClarification: "هل يمكنك توضيح طلبك؟",
      noAnswer: "لم يتم إرجاع إجابة.",
      newChat: "تم بدء محادثة جديدة. يمكنك طرح أي سؤال محاسبي.",
      cacheCleared: (ver) => `تم مسح الذاكرة المؤقتة للمحاسبة (إصدار cache: ${ver ?? "محدّث"}).`,
      cacheFailed: "فشل مسح الذاكرة المؤقتة.",
      requestFailed: (status) => `فشل الطلب برمز HTTP ${status}`,
      unreachable: (msg) => `تعذر الاتصال بخدمة Python API: ${msg}`,
      metrics: "المقاييس",
      period: "الفترة",
      to: "إلى",
      intent: "النية",
      source: "المصدر",
      connected: (name) => `متصل (${name || ".NET API"})`,
      pythonOnly: "خدمة الذكاء الاصطناعي غير متصله بالنظام الخاص بيك",
      offline: "الخدمة غير متصلة",
    },
  };

  function detectLanguage(text) {
    const value = String(text || "");
    const arabicMatches = value.match(ARABIC_RE);
    const latinMatches = value.match(LATIN_RE);
    const arabicCount = arabicMatches ? arabicMatches.length : 0;
    const latinCount = latinMatches ? latinMatches.length : 0;

    if (arabicCount === 0 && latinCount === 0) {
      return null; // Preserve previous language for numbers/dates-only replies
    }
    if (arabicCount > 0 && latinCount === 0) {
      return "ar";
    }
    if (latinCount > 0 && arabicCount === 0) {
      return "en";
    }
    return arabicCount >= latinCount ? "ar" : "en";
  }

  function detectDirection(text, fallbackLang = currentLang) {
    const lang = detectLanguage(text) || fallbackLang;
    return lang === "ar" ? "rtl" : "ltr";
  }

  function t(key, ...args) {
    const dict = UI_TEXT[currentLang] || UI_TEXT.en;
    const entry = dict[key];
    return typeof entry === "function" ? entry(...args) : entry;
  }

  const chatEl = document.getElementById("chat-messages");
  const formEl = document.getElementById("ask-form");
  const inputEl = document.getElementById("question-input");
  const sendBtn = document.getElementById("send-btn");
  const sendBtnLabel = document.getElementById("send-btn-label");
  const newChatBtn = document.getElementById("new-chat-btn");
  const invalidateBtn = document.getElementById("invalidate-cache-btn");
  const convIdEl = document.getElementById("conv-id-display");
  const stateBarEl = document.getElementById("collected-state-bar");
  const healthPillEl = document.getElementById("health-pill");
  const healthTextEl = document.getElementById("health-text");

  let conversationId = sessionStorage.getItem(STORAGE_KEY) || null;
  let currentLang = sessionStorage.getItem(LANG_STORAGE_KEY) === "ar" ? "ar" : "en";
  let isBusy = false;

  inputEl.addEventListener("input", () => {
    const trimmedValue = inputEl.value.trim();
    sendBtn.disabled = !trimmedValue || isBusy == true;
  });

  function setLanguage(lang) {
    if (lang !== "ar" && lang !== "en") return;
    currentLang = lang;
    sessionStorage.setItem(LANG_STORAGE_KEY, currentLang);
    inputEl.dir = currentLang === "ar" ? "rtl" : "ltr";
    updateSendButtonState();
  }

  function setConversationId(id) {
    conversationId = id || null;
    if (conversationId) {
      sessionStorage.setItem(STORAGE_KEY, conversationId);
      convIdEl.textContent = conversationId.slice(0, 12);
      convIdEl.title = conversationId;
    } else {
      sessionStorage.removeItem(STORAGE_KEY);
      convIdEl.textContent = "new";
      convIdEl.title = "";
    }
  }

  function renderChips(container, items) {
    container.innerHTML = "";
    items.forEach(({ label, cls }) => {
      const span = document.createElement("span");
      span.className = `chip ${cls || ""}`.trim();
      span.textContent = label;
      container.appendChild(span);
    });
  }

  function updateContextBarFromResponse(data) {
    const chips = [];
    if (data.status === "needs_clarification") {
      const collected = data.collected_state || {};
      if (Array.isArray(collected.metrics) && collected.metrics.length) {
        chips.push({ label: `${t("metrics")}: ${collected.metrics.join(", ")}` });
      }
      if (collected.period && (collected.period.start_date || collected.period.end_date)) {
        chips.push({
          label: `${t("period")}: ${collected.period.start_date || "?"} ${t("to")} ${collected.period.end_date || "?"}`,
        });
      }
      if (Array.isArray(data.missing_fields) && data.missing_fields.length) {
        chips.push({
          label: `Needs: ${data.missing_fields.join(", ")}`,
          cls: "chip-warn",
        });
      }
    } else if (data.status === "ok") {
      if (Array.isArray(data.metrics) && data.metrics.length) {
        chips.push({ label: `${t("metrics")}: ${data.metrics.join(", ")}` });
      }
      if (data.period && (data.period.start_date || data.period.end_date)) {
        chips.push({
          label: `${t("period")}: ${data.period.start_date || "?"} ${t("to")} ${data.period.end_date || "?"}`,
        });
      }
      if (data.source) {
        chips.push({ label: `${t("source")}: ${data.source}`, cls: "chip-source" });
      }
    }
    stateBarEl.dir = currentLang === "ar" ? "rtl" : "ltr";
    renderChips(stateBarEl, chips);
  }

  // Render plain text safely with simple bold (**text**) and line breaks (no raw HTML injection).
  function appendFormattedParagraphs(parent, text) {
    const lines = String(text || "").split(/\r?\n/);
    lines.forEach((line) => {
      const p = document.createElement("p");
      p.dir = "auto";
      const cleaned = line.replace(/^#{1,6}\s*/, "");
      const parts = cleaned.split(/(\*\*[^*]+\*\*)/g);
      parts.forEach((part) => {
        if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
          const strong = document.createElement("strong");
          strong.textContent = part.slice(2, -2);
          p.appendChild(strong);
        } else {
          p.appendChild(document.createTextNode(part));
        }
      });
      parent.appendChild(p);
    });
  }

  function addMessage(kind, roleLabel, bodyText, metaChips = [], langOverride = null) {
    const welcome = chatEl.querySelector(".welcome-card");
    if (welcome) {
      welcome.remove();
    }

    const msgLang = langOverride || detectLanguage(bodyText) || currentLang;
    const msgDir = detectDirection(bodyText, msgLang);

    const wrapper = document.createElement("div");
    wrapper.className = `message message-${kind}`;
    wrapper.setAttribute("data-lang", msgLang);
    wrapper.dir = msgDir;

    const roleEl = document.createElement("div");
    roleEl.className = "message-role";
    roleEl.textContent = roleLabel;
    wrapper.appendChild(roleEl);

    const bodyEl = document.createElement("div");
    bodyEl.className = "message-body";
    bodyEl.dir = msgDir;
    appendFormattedParagraphs(bodyEl, bodyText);
    wrapper.appendChild(bodyEl);

    if (metaChips.length) {
      const metaEl = document.createElement("div");
      metaEl.className = "message-meta";
      renderChips(metaEl, metaChips);
      wrapper.appendChild(metaEl);
    }

    chatEl.appendChild(wrapper);
    chatEl.scrollTop = chatEl.scrollHeight;
    return wrapper;
  }

  function autoResizeInput() {
    inputEl.style.height = "auto";
    const nextHeight = Math.min(inputEl.scrollHeight, MAX_TEXTAREA_HEIGHT);
    inputEl.style.height = `${nextHeight}px`;
    inputEl.style.overflowY = inputEl.scrollHeight > MAX_TEXTAREA_HEIGHT ? "auto" : "hidden";
  }

  function updateSendButtonState() {
    const hasValidText = inputEl.value.trim().length > 0;
    const shouldDisable = isBusy || !hasValidText;
    const labelText = isBusy ? t("thinking") : t("send");

    sendBtn.disabled = shouldDisable;
    sendBtn.classList.toggle("is-loading", isBusy);
    sendBtn.setAttribute("aria-busy", isBusy ? "true" : "false");
    sendBtn.setAttribute("aria-label", labelText);
    if (sendBtnLabel) {
      sendBtnLabel.textContent = labelText;
    } else {
      sendBtn.textContent = labelText;
    }
  }

  function setBusy(busy) {
    isBusy = Boolean(busy);
    updateSendButtonState();
  }

  async function checkHealth() {
    try {
      const pyRes = await fetch(`${API_BASE}/health`);
      if (!pyRes.ok) throw new Error(`HTTP ${pyRes.status}`);

      const dotnetRes = await fetch(`${API_BASE}/api/data/health`);
      if (dotnetRes.ok) {
        const dotnetData = await dotnetRes.json();
        healthPillEl.className = "status-pill status-ok";
        healthTextEl.textContent = t("connected", dotnetData.company);
      } else {
        healthPillEl.className = "status-pill status-warn";
        healthTextEl.textContent = t("pythonOnly");
      }
    } catch (_err) {
      healthPillEl.className = "status-pill status-error";
      healthTextEl.textContent = t("offline");
    }
  }

  async function sendQuestion(question) {
    const trimmed = question.trim();
    if (!trimmed || isBusy) return;

    const detected = detectLanguage(trimmed);
    if (detected) {
      setLanguage(detected);
    }

    addMessage("user", t("you"), trimmed, [], currentLang);
    inputEl.value = "";
    autoResizeInput();
    setBusy(true);

    const loadingEl = addMessage("assistant", t("assistant"), t("processing"), [], currentLang);

    try {
      const payload = { question: trimmed };
      if (conversationId) {
        payload.conversation_id = conversationId;
      }

      const response = await fetch(`${API_BASE}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await response.json().catch(() => ({}));
      loadingEl.remove();

      if (!response.ok) {
        addMessage(
          "error",
          t("error"),
          data.detail || t("requestFailed", response.status),
          [],
          currentLang
        );
        return;
      }

      if (data.conversation_id) {
        setConversationId(data.conversation_id);
      }
      // updateContextBarFromResponse(data);

      if (data.status === "needs_clarification") {
        const chips = [];
        // if (Array.isArray(data.missing_fields) && data.missing_fields.length) {
        //   chips.push({ label: `Missing: ${data.missing_fields.join(", ")}`, cls: "chip-warn" });
        // }
        addMessage(
          "clarification",
          t("clarification"),
          data.clarification_question || t("fallbackClarification"),
          chips,
          currentLang
        );
      } else if (data.status === "ok") {
        const chips = [];
        if (data.intent) chips.push({ label: `${t("intent")}: ${data.intent}` });
        if (data.period && (data.period.start_date || data.period.end_date)) {
          chips.push({
            label: `${t("period")}: ${data.period.start_date || "?"} ${t("to")} ${data.period.end_date || "?"}`,
          });
        }
        if (data.source) chips.push({ label: `${t("source")}: ${data.source}`, cls: "chip-source" });
        addMessage(
          "assistant",
          t("accountingAssistant"),
          data.answer || t("noAnswer"),
          chips,
          currentLang
        );
      } else {
        addMessage("assistant", t("assistant"), JSON.stringify(data, null, 2), [], currentLang);
      }
    } catch (err) {
      loadingEl.remove();
      addMessage("error", t("networkError"), t("unreachable", err.message), [], currentLang);
    } finally {
      setBusy(false);
      inputEl.focus();
    }
  }

  inputEl.addEventListener("input", () => {
    const typedLang = detectLanguage(inputEl.value);
    inputEl.dir = (typedLang || currentLang) === "ar" ? "rtl" : "ltr";
    autoResizeInput();
    updateSendButtonState();
  });

  formEl.addEventListener("submit", (event) => {
    event.preventDefault();
    sendQuestion(inputEl.value);
  });

  inputEl.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      sendQuestion(inputEl.value);
    }
  });

  document.querySelectorAll(".sample-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      sendQuestion(btn.dataset.question || "");
    });
  });

  newChatBtn.addEventListener("click", () => {
    setConversationId(null);
    stateBarEl.innerHTML = "";
    chatEl.innerHTML = "";
    addMessage("assistant", t("system"), t("newChat"), [], currentLang);
    inputEl.focus();
  });

  invalidateBtn.addEventListener("click", async () => {
    invalidateBtn.disabled = true;
    try {
      const res = await fetch(`${API_BASE}/cache/invalidate`, { method: "POST" });
      const data = await res.json().catch(() => ({}));
      if (res.ok) {
        addMessage(
          "assistant",
          t("system"),
          t("cacheCleared", data.cache_version),
          [],
          currentLang
        );
      } else {
        addMessage("error", t("error"), data.detail || t("cacheFailed"), [], currentLang);
      }
    } catch (err) {
      addMessage("error", t("networkError"), err.message, [], currentLang);
    } finally {
      invalidateBtn.disabled = false;
    }
  });

  setLanguage(currentLang);
  autoResizeInput();
  updateSendButtonState();
  setConversationId(conversationId);
  checkHealth();
})();
