const menuToggle = document.querySelector(".menu-toggle");
const navLinks = document.querySelector(".nav-links");

menuToggle?.addEventListener("click", () => {
  const isExpanded = menuToggle.getAttribute("aria-expanded") === "true";
  menuToggle.setAttribute("aria-expanded", String(!isExpanded));
  menuToggle.setAttribute("aria-label", isExpanded ? "Open navigation" : "Close navigation");
  navLinks?.classList.toggle("open", !isExpanded);
});

navLinks?.querySelectorAll("a").forEach((link) => {
  link.addEventListener("click", () => {
    navLinks.classList.remove("open");
    menuToggle?.setAttribute("aria-expanded", "false");
    menuToggle?.setAttribute("aria-label", "Open navigation");
  });
});

const contactForm = document.querySelector("#site-contact-form");
const contactFormStatus = document.querySelector("#contact-form-status");

contactForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!(contactForm instanceof HTMLFormElement) || !(contactFormStatus instanceof HTMLElement)) return;

  const submitButton = contactForm.querySelector('button[type="submit"]');
  if (!(submitButton instanceof HTMLButtonElement)) return;

  submitButton.disabled = true;
  contactFormStatus.textContent = "Sending your message…";

  try {
    const response = await fetch(contactForm.action, {
      method: "POST",
      body: new FormData(contactForm),
      headers: { "X-Requested-With": "XMLHttpRequest" },
    });
    const result = await response.json();
    if (!response.ok || !result.success) {
      throw new Error(result.error || `Contact request failed with status ${response.status}.`);
    }

    contactForm.reset();
    contactFormStatus.textContent = "Thanks! Your message has been sent.";
  } catch (error) {
    console.error("Contact form submission failed:", error);
    contactFormStatus.textContent = "We couldn’t send your message. Please try again or call us.";
  } finally {
    submitButton.disabled = false;
  }
});

const adventureCategories = [...document.querySelectorAll(".adventure-category")];
const libraryPanels = [...document.querySelectorAll("[data-library-category]")];
const activityHint = document.querySelector(".activity-hint");
const mascotMessage = document.querySelector("#mascot-message");
const trailMessage = document.querySelector("#trail-message");
const trailCount = document.querySelector("#trail-count");

function encourageMascot(message) {
  if (mascotMessage) {
    mascotMessage.textContent = message;
  }
}

const categoryNames = {
  phonics: "Phonics",
  grammar: "Grammar",
  reading: "Reading",
  "word-play": "Word play",
};

adventureCategories.forEach((tab) => {
  const panel = document.getElementById(tab.getAttribute("aria-controls"));
  if (!(panel instanceof HTMLElement)) {
    throw new Error(`Missing lesson panel for "${tab.dataset.filter}".`);
  }
  const lessonCount = panel.querySelectorAll(".library-links a").length;
  const count = tab.querySelector("[data-category-count]");
  if (count) count.textContent = String(lessonCount);

  if (lessonCount === 0) {
    const emptyMessage = document.createElement("p");
    emptyMessage.className = "library-empty";
    emptyMessage.textContent = "There are no lessons on this trail yet. Ask a grown-up to check what’s available for you.";
    panel.append(emptyMessage);
  }

  tab.addEventListener("click", () => selectLessonCategory(tab, true));
  tab.addEventListener("keydown", (event) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    const currentIndex = adventureCategories.indexOf(tab);
    const step = event.key === "ArrowRight" ? 1 : -1;
    const nextTab = adventureCategories[(currentIndex + step + adventureCategories.length) % adventureCategories.length];
    nextTab.focus();
    selectLessonCategory(nextTab, true);
  });
});

function selectLessonCategory(tab, scrollToPanel = false) {
  const category = tab.dataset.filter;
  const panel = document.getElementById(tab.getAttribute("aria-controls"));
  if (!(panel instanceof HTMLElement) || !categoryNames[category]) {
    throw new Error(`Unable to open the "${category}" lesson category.`);
  }

  adventureCategories.forEach((item) => {
    const selected = item === tab;
    item.classList.toggle("active", selected);
    item.setAttribute("aria-selected", String(selected));
    item.tabIndex = selected ? 0 : -1;
  });

  libraryPanels.forEach((item) => {
    item.hidden = item !== panel;
  });

  const lessonCount = panel.querySelectorAll(".library-links a").length;
  if (trailMessage) {
    trailMessage.textContent = `Let’s explore ${categoryNames[category]}! Pick a lesson below.`;
  }
  if (trailCount) {
    trailCount.textContent = `${lessonCount} ${lessonCount === 1 ? "lesson" : "lessons"} on this trail`;
  }
  if (activityHint) {
    activityHint.textContent = `${lessonCount} ${lessonCount === 1 ? "lesson" : "lessons"} ready in ${categoryNames[category]}. Pick one to start!`;
  }
  encourageMascot(`Let’s explore ${categoryNames[category]} together!`);
  if (scrollToPanel) {
    const behavior = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
    panel.scrollIntoView({ behavior, block: "start" });
  }
}

const initialAdventureCategory = adventureCategories.find((tab) => tab.getAttribute("aria-selected") === "true");
if (initialAdventureCategory) selectLessonCategory(initialAdventureCategory);

const mapCard = document.querySelector(".map-card");
const mapPin = document.querySelector(".map-pin");

mapPin?.addEventListener("click", () => {
  const isOpen = mapCard?.classList.toggle("is-open") ?? false;
  mapPin.setAttribute("aria-label", isOpen ? "Hide WordRoots location details" : "Show WordRoots location");
});

const revealElements = document.querySelectorAll(".reveal");
if ("IntersectionObserver" in window) {
  const revealObserver = new IntersectionObserver((entries, observer) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("visible");
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.12 });
  revealElements.forEach((element) => revealObserver.observe(element));
} else {
  revealElements.forEach((element) => element.classList.add("visible"));
}

const sections = [...document.querySelectorAll("main section[id]")];
const sectionObserver = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (!entry.isIntersecting) return;
    document.querySelectorAll(".nav-link").forEach((link) => {
      link.classList.toggle("active", link.getAttribute("href") === `#${entry.target.id}`);
    });
  });
}, { rootMargin: "-35% 0px -55% 0px" });
sections.forEach((section) => sectionObserver.observe(section));
