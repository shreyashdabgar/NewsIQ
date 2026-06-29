const API = {
  async request(url, options = {}) {
    const config = {
      headers: { "Content-Type": "application/json", ...options.headers },
      credentials: "same-origin",
      ...options,
    };
    if (config.body && typeof config.body === "object" && !(config.body instanceof FormData)) {
      config.body = JSON.stringify(config.body);
    }
    const response = await fetch(url, config);
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.error || "Request failed");
    }
    return data;
  },

  login(email, password) {
    return this.request("/api/auth/login", { method: "POST", body: { email, password } });
  },

  register(fullName, email, password, confirmPassword) {
    return this.request("/api/auth/register", {
      method: "POST",
      body: { full_name: fullName, email, password, confirm_password: confirmPassword },
    });
  },

  logout() {
    return this.request("/api/auth/logout", { method: "POST" });
  },

  me() {
    return this.request("/api/auth/me");
  },

  analyzeText(text) {
    return this.request("/api/analyze/text", { method: "POST", body: { text } });
  },

  analyzeUrl(url) {
    return this.request("/api/analyze/url", { method: "POST", body: { url } });
  },

  getHistory() {
    return this.request("/api/history");
  },

  getResult(id) {
    return this.request(`/api/history/${id}`);
  },

  submitFeedback(payload) {
    return this.request("/api/feedback", { method: "POST", body: payload });
  },
};

function showMessage(el, message, isError = false) {
  if (!el) return;
  el.textContent = message;
  el.style.display = "block";
  el.style.color = isError ? "#991b1b" : "#065f46";
  el.style.background = isError ? "#fee2e2" : "#d1fae5";
  el.style.padding = "10px 14px";
  el.style.borderRadius = "6px";
  el.style.marginBottom = "16px";
}

function bindLoginForm() {
  const form = document.querySelector(".login-form");
  const msg = document.getElementById("form-message");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = form.querySelector("#email")?.value.trim();
    const password = form.querySelector("#password")?.value;
    try {
      await API.login(email, password);
      window.location.href = "/dashboard";
    } catch (err) {
      showMessage(msg, err.message, true);
    }
  });
}

function bindRegisterForm() {
  const form = document.querySelector(".register-form");
  const msg = document.getElementById("form-message");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fullName = form.querySelector("#fullname")?.value.trim();
    const email = form.querySelector("#email")?.value.trim();
    const password = form.querySelector("#password")?.value;
    const confirm = form.querySelector("#confirm-password")?.value;
    try {
      await API.register(fullName, email, password, confirm);
      window.location.href = "/dashboard";
    } catch (err) {
      showMessage(msg, err.message, true);
    }
  });
}

function bindFeedbackForm() {
  const form = document.querySelector(".feedback-form");
  const msg = document.getElementById("form-message");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const username = form.querySelector("#username")?.value.trim();
    const category = form.querySelector("#category")?.value;
    const rating = form.querySelector('input[name="rating"]:checked')?.value;
    const comments = form.querySelector("#comments")?.value.trim();
    try {
      await API.submitFeedback({ username, category, rating, comments });
      showMessage(msg, "Thank you! Your feedback was submitted successfully.");
      form.reset();
    } catch (err) {
      showMessage(msg, err.message, true);
    }
  });
}

function bindDashboardForm() {
  const form = document.getElementById("analyze-form");
  const msg = document.getElementById("form-message");
  const btn = document.getElementById("analyze-btn");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const mode = form.querySelector('input[name="mode"]:checked')?.value || "text";
    btn.disabled = true;
    btn.textContent = "Analyzing...";
    try {
      let data;
      if (mode === "url") {
        const url = form.querySelector("#url-input")?.value.trim();
        data = await API.analyzeUrl(url);
      } else {
        const text = form.querySelector("#text-input")?.value.trim();
        data = await API.analyzeText(text);
      }
      window.location.href = `/result/${data.result.id}`;
    } catch (err) {
      showMessage(msg, err.message, true);
      btn.disabled = false;
      btn.textContent = "Run Analysis";
    }
  });

  document.querySelectorAll('input[name="mode"]').forEach((radio) => {
    radio.addEventListener("change", () => {
      const isUrl = radio.value === "url" && radio.checked;
      document.getElementById("text-panel").style.display = isUrl ? "none" : "block";
      document.getElementById("url-panel").style.display = isUrl ? "block" : "none";
    });
  });
}

async function loadHistoryTable() {
  const tbody = document.getElementById("history-body");
  const empty = document.getElementById("history-empty");
  if (!tbody) return;

  try {
    const data = await API.getHistory();
    tbody.innerHTML = "";
    if (!data.history.length) {
      if (empty) empty.style.display = "block";
      return;
    }
    if (empty) empty.style.display = "none";
    data.history.forEach((item) => {
      const badgeClass = item.is_fake ? "badge-fake" : "badge-real";
      const row = document.createElement("tr");
      row.innerHTML = `
        <td>${item.created_at}</td>
        <td>${escapeHtml(item.snippet || item.content || item.source_url || "")}</td>
        <td>${escapeHtml(item.input_type || "Text Input")}</td>
        <td><span class="badge ${badgeClass}">${item.label}</span></td>
        <td><a href="/result/${item.id}" class="view-link">View Details</a></td>
      `;
      tbody.appendChild(row);
    });
  } catch (err) {
    if (empty) {
      empty.textContent = err.message;
      empty.style.display = "block";
    }
  }
}

async function loadResultPage() {
  const container = document.getElementById("result-container");
  if (!container) return;

  const detectionId = container.dataset.id;
  if (!detectionId) {
    container.innerHTML = "<p>No analysis selected. <a href='/dashboard'>Run a new scan</a>.</p>";
    return;
  }

  try {
    const data = await API.getResult(detectionId);
    renderResult(data.result);
  } catch (err) {
    container.innerHTML = `<p style="color:#991b1b;">${escapeHtml(err.message)}</p>`;
  }
}

function renderResult(item) {
  const progress = document.querySelector(".circular-progress");
  const scoreValue = document.querySelector(".score-value");
  const statusBadge = document.querySelector(".status-badge");
  const scannedText = document.querySelector(".scanned-text");
  const metricsList = document.querySelector(".metrics-list");

  if (progress) progress.style.setProperty("--progress", `${item.fake_score}%`);
  if (scoreValue) scoreValue.textContent = `${item.fake_score}%`;
  if (statusBadge) {
    statusBadge.textContent = item.status_text;
    statusBadge.className = `status-badge ${item.is_fake ? "status-fake" : "status-real"}`;
  }
  if (scannedText) {
    scannedText.textContent = item.source_url
      ? `${item.source_url}\n\n${item.content?.slice(0, 400) || ""}`
      : `"${item.content || ""}"`;
  }
  if (metricsList && item.metrics) {
    metricsList.innerHTML = `
      <li><span>Classifier Model</span><span>${escapeHtml(item.metrics.classifier_model)}</span></li>
      <li><span>Sensationalist Words Found</span><span style="color:${item.is_fake ? "#ff4d4d" : "#065f46"};">${escapeHtml(item.metrics.sensationalist_words)}</span></li>
      <li><span>Source Domain Verification</span><span style="color:${item.is_fake ? "#ff4d4d" : "#065f46"};">${escapeHtml(item.metrics.source_domain)}</span></li>
      <li><span>Linguistic Pattern Match</span><span>${escapeHtml(item.metrics.linguistic_pattern_match)}</span></li>
    `;
  }
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function updateNavAuth() {
  const authSlot = document.getElementById("nav-auth");
  if (!authSlot) return;
  try {
    const data = await API.me();
    if (data.authenticated) {
      authSlot.innerHTML = `
        <a href="/dashboard">Dashboard</a>
        <a href="/logout" class="btn-login">Logout (${escapeHtml(data.user.full_name.split(" ")[0])})</a>
      `;
    }
  } catch {
    /* guest nav stays as-is */
  }
}

document.addEventListener("DOMContentLoaded", () => {
  bindLoginForm();
  bindRegisterForm();
  bindFeedbackForm();
  bindDashboardForm();
  loadHistoryTable();
  loadResultPage();
  updateNavAuth();
});
