/* Infinitle form guard: "I'm not a robot" checkbox + Web3Forms hCaptcha.
   Light: hCaptcha script lazy-loads only when a visitor interacts with a form.
   Server-side enforcement requires hCaptcha enabled in the Web3Forms dashboard. */
(function () {
  if (window.__infFormGuard) return;
  window.__infFormGuard = true;
  var LABELS = {
    en: "I'm not a robot",
    ar: "أنا لست روبوتًا",
    fr: "Je ne suis pas un robot",
    tr: "Robot değilim",
    ckb: "من ڕۆبۆت نیم"
  };
  var lang = (document.documentElement.lang || "en").toLowerCase().split("-")[0];
  var label = LABELS[lang] || LABELS.en;
  var captchaLoaded = false;
  function loadCaptcha() {
    if (captchaLoaded) return;
    captchaLoaded = true;
    var s = document.createElement("script");
    s.src = "https://web3forms.com/client/script.js";
    s.async = true;
    s.defer = true;
    document.head.appendChild(s);
  }
  function isWeb3Form(f) {
    if ((f.action || "").indexOf("api.web3forms.com") !== -1) return true;
    return !!f.querySelector('input[name="access_key"]');
  }
  function guard(f) {
    if (!isWeb3Form(f) || f.dataset.infGuarded) return;
    f.dataset.infGuarded = "1";
    if (!f.querySelector('input[name="botcheck"]')) {
      var honey = document.createElement("input");
      honey.type = "checkbox";
      honey.name = "botcheck";
      honey.style.display = "none";
      honey.tabIndex = -1;
      honey.autocomplete = "off";
      f.appendChild(honey);
    }
    if (!document.getElementById("inf-form-guard-css")) {
      var st = document.createElement("style");
      st.id = "inf-form-guard-css";
      st.textContent = ".h-captcha{max-width:100%;overflow:hidden}.h-captcha iframe{max-width:100%}";
      document.head.appendChild(st);
    }
    var box = f.querySelector('input[name="not_robot"]');
    if (box) {
      var honeyAncestor = box.closest(".adv-honey,.honey,.hp,.nl-honey,.inf-honey,[aria-hidden='true']");
      if (honeyAncestor && honeyAncestor !== f) {
        var wrapEl = box.closest("label");
        var capEl = f.querySelector(".h-captcha");
        honeyAncestor.after(capEl || wrapEl);
        if (capEl && wrapEl) capEl.before(wrapEl);
      }
      var existingSpan = box.closest("label") && box.closest("label").querySelector("span");
      if (existingSpan) existingSpan.textContent = label;
    }
    if (!box) {
      var wrap = document.createElement("label");
      wrap.className = "inf-not-robot";
      wrap.style.cssText = "display:flex;gap:8px;align-items:center;font-size:14px;margin:10px 0;cursor:pointer";
      box = document.createElement("input");
      box.type = "checkbox";
      box.name = "not_robot";
      box.value = "yes";
      box.required = true;
      var span = document.createElement("span");
      span.textContent = label;
      wrap.appendChild(box);
      wrap.appendChild(span);
      var btn = f.querySelector('button[type="submit"],input[type="submit"]');
      if (btn && btn.parentNode === f) f.insertBefore(wrap, btn);
      else f.appendChild(wrap);
    }
    if (!f.querySelector(".h-captcha")) {
      var cap = document.createElement("div");
      cap.className = "h-captcha";
      cap.setAttribute("data-captcha", "true");
      box.closest("label").after(cap);
    }
    f.addEventListener("focusin", loadCaptcha, { once: true });
    f.addEventListener("click", loadCaptcha, { once: true });
    f.addEventListener("submit", function (e) {
      if (!box.checked) {
        e.preventDefault();
        e.stopImmediatePropagation();
        box.focus();
        box.reportValidity && box.reportValidity();
      }
    }, true);
  }
  function scan() {
    document.querySelectorAll("form").forEach(guard);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", scan);
  else scan();
})();
