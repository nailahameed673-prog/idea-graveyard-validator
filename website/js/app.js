document.documentElement.classList.add("js-enabled");

const themeToggle = document.querySelector("#theme-toggle");
const storedTheme = window.localStorage.getItem("idea-graveyard-theme");
if (storedTheme === "light" || storedTheme === "dark") {
  document.documentElement.dataset.theme = storedTheme === "light" ? "light" : "";
}

const updateThemeControl = () => {
  if (!themeToggle) return;
  const isLight = document.documentElement.dataset.theme === "light";
  themeToggle.setAttribute("aria-label", isLight ? "Switch to dark mode" : "Switch to light mode");
  themeToggle.querySelector(".theme-label").textContent = isLight ? "Dark" : "Light";
  themeToggle.querySelector("[aria-hidden='true']").textContent = isLight ? "☾" : "☼";
};

if (themeToggle) {
  updateThemeControl();
  themeToggle.addEventListener("click", () => {
    const nextTheme = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    if (nextTheme === "light") {
      document.documentElement.dataset.theme = "light";
    } else {
      delete document.documentElement.dataset.theme;
    }
    window.localStorage.setItem("idea-graveyard-theme", nextTheme);
    updateThemeControl();
  });
}

const menuToggle = document.querySelector(".menu-toggle");
const navLinks = document.querySelector(".nav-links");

if (menuToggle && navLinks) {
  menuToggle.addEventListener("click", () => {
    const isOpen = navLinks.classList.toggle("open");
    menuToggle.setAttribute("aria-expanded", String(isOpen));
    menuToggle.setAttribute("aria-label", isOpen ? "Close navigation" : "Toggle navigation");
  });

  navLinks.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => {
      navLinks.classList.remove("open");
      menuToggle.setAttribute("aria-expanded", "false");
      menuToggle.setAttribute("aria-label", "Toggle navigation");
    });
  });
}

document.querySelectorAll(".password-toggle").forEach((button) => {
  button.addEventListener("click", () => {
    const input = button.parentElement.querySelector("input");
    if (!input) return;
    input.type = input.type === "password" ? "text" : "password";
    button.textContent = input.type === "password" ? "Show" : "Hide";
    button.setAttribute("aria-label", input.type === "password" ? "Show password" : "Hide password");
    button.setAttribute("aria-pressed", String(input.type !== "password"));
  });
});

document.querySelectorAll("form[method='post']").forEach((form) => {
  form.addEventListener("submit", () => {
    const submitButton = form.querySelector("button[type='submit']");
    if (!submitButton || !form.checkValidity()) return;
    submitButton.disabled = true;
    submitButton.setAttribute("aria-busy", "true");
    submitButton.dataset.originalLabel = submitButton.textContent.trim();
    submitButton.textContent = "Submitting…";
  });
});

document.querySelectorAll("[data-filter]").forEach((input) => {
  input.addEventListener("input", () => {
    const query = input.value.toLowerCase().trim();
    document.querySelectorAll(input.dataset.filter).forEach((item) => {
      item.classList.toggle("hidden", !item.textContent.toLowerCase().includes(query));
    });
  });
});

const categoryFilter = document.querySelector("#graveyard-category");
const graveyardSearch = document.querySelector("#graveyard-search");
if (categoryFilter && graveyardSearch) {
  const applyGraveyardFilters = () => {
    const query = graveyardSearch.value.toLowerCase().trim();
    const category = categoryFilter.value.toLowerCase();
    document.querySelectorAll(".startup-card").forEach((card) => {
      const matchesText = card.textContent.toLowerCase().includes(query);
      const matchesCategory = !category || card.dataset.category.toLowerCase() === category;
      card.classList.toggle("hidden", !matchesText || !matchesCategory);
    });
  };
  categoryFilter.addEventListener("change", applyGraveyardFilters);
  graveyardSearch.addEventListener("input", applyGraveyardFilters);
}

document.querySelectorAll(".remove-idea").forEach((button) => {
  button.addEventListener("click", () => {
    const item = button.closest(".saved-item");
    if (item) item.remove();
  });
});

const markReadButton = document.querySelector("#mark-read");
if (markReadButton) {
  markReadButton.addEventListener("click", () => {
    document.querySelectorAll(".notification").forEach((item) => item.classList.add("hidden"));
    markReadButton.textContent = "All notifications marked read";
  });
}

document.querySelectorAll("[data-open-dialog]").forEach((button) => {
  button.addEventListener("click", () => {
    const dialog = document.getElementById(button.dataset.openDialog);
    if (dialog && typeof dialog.showModal === "function") dialog.showModal();
  });
});

document.querySelectorAll("[data-close-dialog]").forEach((button) => {
  button.addEventListener("click", () => {
    const dialog = button.closest("dialog");
    if (dialog) dialog.close();
  });
});

document.querySelectorAll("dialog").forEach((dialog) => {
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
});

const carousel = document.querySelector(".carousel");
if (carousel) {
  const prompts = [
    ["What would I need to learn from five real customers before building this?", "A customer discovery prompt"],
    ["Which assumption would make this idea fail if it turns out to be wrong?", "A risk validation prompt"],
    ["What is the smallest experiment that can test whether people will pay?", "A business model prompt"],
  ];
  let promptIndex = 0;
  const quote = carousel.querySelector("blockquote");
  const caption = carousel.querySelector(".carousel-slide p");
  const position = carousel.querySelector(".carousel-position");
  const showPrompt = (direction) => {
    promptIndex = (promptIndex + direction + prompts.length) % prompts.length;
    quote.textContent = prompts[promptIndex][0];
    caption.textContent = prompts[promptIndex][1];
    position.textContent = `${promptIndex + 1} / ${prompts.length}`;
  };
  carousel.querySelector(".carousel-prev").addEventListener("click", () => showPrompt(-1));
  carousel.querySelector(".carousel-next").addEventListener("click", () => showPrompt(1));
}

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const revealItems = document.querySelectorAll(".card, .hero-copy, .home-cta, .progress-animate, .stats-strip");
revealItems.forEach((item) => item.classList.add("reveal"));

const animateCount = (element) => {
  if (element.dataset.animated === "true") return;
  element.dataset.animated = "true";
  const target = Number(element.dataset.count);
  if (!Number.isFinite(target) || reduceMotion) return;
  const startedAt = performance.now();
  const update = (now) => {
    const progress = Math.min((now - startedAt) / 850, 1);
    element.textContent = String(Math.round(target * (1 - Math.pow(1 - progress, 3))));
    if (progress < 1) window.requestAnimationFrame(update);
  };
  element.textContent = "0";
  window.requestAnimationFrame(update);
};

const animateScore = (element) => {
  if (element.dataset.animated === "true") return;
  element.dataset.animated = "true";
  const value = Number(element.dataset.score);
  const text = element.querySelector("span");
  if (!Number.isFinite(value) || !text || reduceMotion) return;

  const numberNode = text.firstChild;
  const startedAt = performance.now();
  const duration = 950;
  const update = (now) => {
    const progress = Math.min((now - startedAt) / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    numberNode.nodeValue = String(Math.round(value * eased));
    if (progress < 1) window.requestAnimationFrame(update);
  };
  numberNode.nodeValue = "0";
  window.requestAnimationFrame(update);
};

if (reduceMotion || !("IntersectionObserver" in window)) {
  revealItems.forEach((item) => item.classList.add("is-visible"));
  document.querySelectorAll(".count-up").forEach(animateCount);
  document.querySelectorAll(".animated-score").forEach(animateScore);
} else {
  const observer = new IntersectionObserver((entries, currentObserver) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add("is-visible");
      if (entry.target.matches(".card")) {
        entry.target.querySelectorAll(".animated-score").forEach(animateScore);
      }
      if (entry.target.matches(".stats-strip")) {
        entry.target.querySelectorAll(".count-up").forEach(animateCount);
      }
      if (entry.target.matches(".animated-score")) animateScore(entry.target);
      currentObserver.unobserve(entry.target);
    });
  }, { threshold: 0.12, rootMargin: "0px 0px -24px 0px" });
  revealItems.forEach((item) => observer.observe(item));
}

const heroVideo = document.querySelector(".hero-video");
if (heroVideo) {
  heroVideo.addEventListener("error", () => heroVideo.classList.add("is-unavailable"));
  const videoSource = heroVideo.querySelector("source[data-src]");
  const connection = navigator.connection;
  const slowConnection = Boolean(connection && (connection.saveData || /2g/.test(connection.effectiveType || "")));
  const videoAvailable = heroVideo.dataset.videoReady === "true";
  const shouldLoadVideo = videoAvailable && !reduceMotion && !slowConnection && window.matchMedia("(min-width: 861px)").matches;
  if (videoSource && shouldLoadVideo) {
    videoSource.src = videoSource.dataset.src;
    heroVideo.load();
  } else {
    heroVideo.classList.add("is-unavailable");
    heroVideo.removeAttribute("autoplay");
  }
}

const heroLoginForm = document.querySelector("#hero-login-form");
if (heroLoginForm) {
  const emailInput = heroLoginForm.querySelector("#email");
  const passwordInput = heroLoginForm.querySelector("#password");
  const emailError = heroLoginForm.querySelector("#hero-email-error");
  const passwordError = heroLoginForm.querySelector("#hero-password-error");

  const validateLoginField = (input, message) => {
    let error = "";
    if (input.validity.valueMissing) {
      error = input === emailInput ? "Enter your email address." : "Enter your password.";
    } else if (input === emailInput && input.validity.typeMismatch) {
      error = "Enter a valid email address.";
    }
    message.textContent = error;
    input.setAttribute("aria-invalid", String(Boolean(error)));
    return !error;
  };

  [[emailInput, emailError], [passwordInput, passwordError]].forEach(([input, message]) => {
    ["input", "blur", "invalid"].forEach((eventName) => {
      input.addEventListener(eventName, () => validateLoginField(input, message));
    });
  });

  heroLoginForm.addEventListener("submit", (event) => {
    const emailValid = validateLoginField(emailInput, emailError);
    const passwordValid = validateLoginField(passwordInput, passwordError);
    if (!emailValid || !passwordValid) {
      event.preventDefault();
      (!emailValid ? emailInput : passwordInput).focus();
      return;
    }
    const submitButton = heroLoginForm.querySelector("button[type='submit']");
    submitButton.disabled = true;
    submitButton.setAttribute("aria-busy", "true");
    submitButton.textContent = "Signing in…";
  });
}

const googleDemoButton = document.querySelector("#google-demo-button");
if (googleDemoButton) {
  googleDemoButton.addEventListener("click", () => {
    document.querySelector("#google-demo-note").textContent = "Google sign-in is a visual demo and is not connected.";
  });
}
