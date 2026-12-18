/* =========================================================
   CONFIGURATION
   ---------------------------------------------------------
   To make the contact form send real emails:
   1. Create a free form at https://formspree.io
   2. Paste your endpoint below, e.g. "https://formspree.io/f/xxxxxxx"
   ========================================================= */
const FORM_ENDPOINT = "";

/* Words shown by the typing effect (edit freely, keep them true!) */
const TYPING_WORDS = [
  "B.Tech CSE (Data Science)",
  "Python & Excel Learner",
  "Turning data into insights",
];

/* =========================================================
   1. MOBILE MENU
   ========================================================= */
const navToggle = document.getElementById("nav-toggle");
const navMenu = document.getElementById("nav-menu");
const navLinks = document.querySelectorAll(".nav__link");

navToggle.addEventListener("click", () => {
  const isOpen = navMenu.classList.toggle("open");
  navToggle.classList.toggle("open", isOpen);
  navToggle.setAttribute("aria-expanded", isOpen);
});

// Close the menu when a link is clicked
navLinks.forEach((link) => {
  link.addEventListener("click", () => {
    navMenu.classList.remove("open");
    navToggle.classList.remove("open");
    navToggle.setAttribute("aria-expanded", "false");
  });
});

/* =========================================================
   2. HEADER STYLE + BACK-TO-TOP BUTTON (on scroll)
   ========================================================= */
const header = document.getElementById("header");
const backTop = document.getElementById("back-top");

function handleScroll() {
  header.classList.toggle("scrolled", window.scrollY > 40);
  backTop.classList.toggle("show", window.scrollY > 500);
}
window.addEventListener("scroll", handleScroll, { passive: true });
handleScroll();

backTop.addEventListener("click", () => {
  window.scrollTo({ top: 0, behavior: "smooth" });
});

/* =========================================================
   3. ACTIVE NAV LINK (highlights the section you're viewing)
   ========================================================= */
const sections = document.querySelectorAll("main section[id]");

const sectionObserver = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        navLinks.forEach((link) => {
          link.classList.toggle(
            "active",
            link.getAttribute("href") === `#${entry.target.id}`
          );
        });
      }
    });
  },
  { rootMargin: "-45% 0px -50% 0px" }
);
sections.forEach((section) => sectionObserver.observe(section));

/* =========================================================
   4. SCROLL REVEAL ANIMATION
   ========================================================= */
const revealElements = document.querySelectorAll(".reveal");

const revealObserver = new IntersectionObserver(
  (entries, observer) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("visible");
        observer.unobserve(entry.target); // animate only once
      }
    });
  },
  { threshold: 0.15 }
);

// Small stagger so sibling cards appear one after another
revealElements.forEach((el, index) => {
  el.style.transitionDelay = `${(index % 4) * 0.08}s`;
  revealObserver.observe(el);
});

/* =========================================================
   5. SKILL BARS (fill when visible)
   ========================================================= */
const skillFills = document.querySelectorAll(".skill__fill");

const skillObserver = new IntersectionObserver(
  (entries, observer) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.style.width = `${entry.target.dataset.level}%`;
        observer.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.5 }
);
skillFills.forEach((bar) => skillObserver.observe(bar));

/* =========================================================
   6. TYPING EFFECT
   ========================================================= */
const typingEl = document.getElementById("typing-text");
let wordIndex = 0;
let charIndex = 0;
let isDeleting = false;

function typeEffect() {
  const currentWord = TYPING_WORDS[wordIndex];

  if (isDeleting) {
    charIndex--;
  } else {
    charIndex++;
  }

  typingEl.textContent = currentWord.substring(0, charIndex);

  let delay = isDeleting ? 40 : 80;

  if (!isDeleting && charIndex === currentWord.length) {
    delay = 1800;            // pause at end of word
    isDeleting = true;
  } else if (isDeleting && charIndex === 0) {
    isDeleting = false;
    wordIndex = (wordIndex + 1) % TYPING_WORDS.length;
    delay = 400;
  }

  setTimeout(typeEffect, delay);
}
typeEffect();

/* =========================================================
   7. CONTACT FORM (validation + optional sending)
   ========================================================= */
const form = document.getElementById("contact-form");
const statusEl = document.getElementById("form-status");

function setError(fieldId, message) {
  const input = document.getElementById(fieldId);
  const errorEl = document.getElementById(`${fieldId}-error`);
  input.parentElement.classList.toggle("invalid", Boolean(message));
  errorEl.textContent = message;
}

function validateForm() {
  const name = form.name.value.trim();
  const email = form.email.value.trim();
  const message = form.message.value.trim();
  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  let valid = true;

  if (name.length < 2) {
    setError("name", "Please enter your name.");
    valid = false;
  } else setError("name", "");

  if (!emailPattern.test(email)) {
    setError("email", "Please enter a valid email address.");
    valid = false;
  } else setError("email", "");

  if (message.length < 10) {
    setError("message", "Message should be at least 10 characters.");
    valid = false;
  } else setError("message", "");

  return valid;
}

function showStatus(text, type) {
  statusEl.textContent = text;
  statusEl.className = `form__status ${type}`;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  statusEl.textContent = "";

  if (!validateForm()) return;

  // No endpoint set yet -> tell the developer what to do
  if (!FORM_ENDPOINT) {
    showStatus(
      "Form is not connected yet. Add your Formspree URL in script.js (FORM_ENDPOINT).",
      "info"
    );
    return;
  }

  const submitBtn = form.querySelector("button[type='submit']");
  submitBtn.disabled = true;
  submitBtn.textContent = "Sending...";

  try {
    const response = await fetch(FORM_ENDPOINT, {
      method: "POST",
      headers: { Accept: "application/json" },
      body: new FormData(form),
    });

    if (response.ok) {
      showStatus("Thank you! Your message has been sent.", "success");
      form.reset();
    } else {
      showStatus("Something went wrong. Please try again.", "error");
    }
  } catch (error) {
    showStatus("Network error. Please check your connection.", "error");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Send Message";
  }
});

// Clear an error as soon as the user starts fixing it
["name", "email", "message"].forEach((id) => {
  document.getElementById(id).addEventListener("input", () => setError(id, ""));
});

/* =========================================================
   8. FOOTER YEAR
   ========================================================= */
document.getElementById("year").textContent = new Date().getFullYear();

/* =========================================================
   9. PROJECT BUTTONS (GitHub + Live Demo)
   ---------------------------------------------------------
   1. Put your real GitHub username below AFTER you've pushed the projects.
   2. For a live demo, add the URL to the card's data-demo="" attribute in index.html.
   Buttons without a link stay greyed out, so there are no fake links.
   ========================================================= */
const GITHUB_USERNAME = "";                    // e.g. "nikk-dev" (leave empty until ready)
const PROJECTS_REPO = "data-analyst-projects"; // name of your projects repository

function disableLink(link, message) {
  link.removeAttribute("href");
  link.classList.add("is-disabled");
  link.setAttribute("aria-disabled", "true");
  link.title = message;
}

document.querySelectorAll(".project[data-folder]").forEach((card) => {
  const githubBtn = card.querySelector(".js-github");
  const demoBtn = card.querySelector(".js-demo");

  if (GITHUB_USERNAME) {
    githubBtn.href = `https://github.com/${GITHUB_USERNAME}/${PROJECTS_REPO}/tree/main/${card.dataset.folder}`;
  } else {
    disableLink(githubBtn, "GitHub link will be added after publishing");
  }

  if (card.dataset.demo) {
    demoBtn.href = card.dataset.demo;
  } else {
    disableLink(demoBtn, "Live demo not available yet");
  }
});