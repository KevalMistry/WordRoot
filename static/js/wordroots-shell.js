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

function showMediaFallback(image) {
  const label = image.alt.trim() || "Image unavailable";
  const fallback = document.createElement("span");
  const icon = document.createElement("span");
  const text = document.createElement("strong");

  fallback.className = "wordroots-image-fallback";
  fallback.setAttribute("role", "img");
  fallback.setAttribute("aria-label", label);
  icon.className = "wordroots-image-fallback-icon";
  icon.setAttribute("aria-hidden", "true");
  icon.textContent = "✦";
  text.textContent = label;
  fallback.append(icon, text);
  image.replaceWith(fallback);
}

function fallbackIfMissing(image) {
  if (image.complete && image.naturalWidth === 0 && image.isConnected) {
    showMediaFallback(image);
  }
}

document.addEventListener("error", (event) => {
  const image = event.target;
  if (image instanceof HTMLImageElement && image.src.includes("/media/")) {
    showMediaFallback(image);
  }
}, true);

document.querySelectorAll('img[src*="/media/"]').forEach(fallbackIfMissing);

const rootyHelper = document.querySelector("[data-rooty-activity-helper]");
if (rootyHelper instanceof HTMLElement) {
  const listenButton = rootyHelper.querySelector("[data-rooty-listen]");
  const helperCopy = rootyHelper.querySelector("[data-rooty-helper-copy]");
  const audioStatus = rootyHelper.querySelector("[data-rooty-audio-status]");
  const instruction = document.querySelector(
    "[data-activity-instructions], .activity-instruction, .activity-description, .activity-subtitle, .quiz-subtitle, .reading-subtitle, .instruction-text, .lead"
  );
  const instructionText = instruction?.textContent?.trim().replace(/\s+/g, " ");
  const defaultHelperCopy = helperCopy instanceof HTMLElement
    ? helperCopy.textContent
    : "";
  const speechAvailable =
    "speechSynthesis" in window &&
    typeof SpeechSynthesisUtterance !== "undefined";

  const resetListenButton = () => {
    if (listenButton instanceof HTMLButtonElement) {
      listenButton.textContent = "Hear directions";
      listenButton.setAttribute("aria-pressed", "false");
    }
    if (helperCopy instanceof HTMLElement) {
      helperCopy.textContent = defaultHelperCopy;
    }
  };

  if (
    listenButton instanceof HTMLButtonElement &&
    instructionText &&
    speechAvailable
  ) {
    listenButton.hidden = false;
    listenButton.addEventListener("click", () => {
      if (window.speechSynthesis.speaking) {
        window.speechSynthesis.cancel();
        resetListenButton();
        return;
      }

      const utterance = new SpeechSynthesisUtterance(instructionText);
      utterance.lang = document.documentElement.lang || "en";
      utterance.onend = resetListenButton;
      utterance.onerror = () => {
        if (audioStatus) {
          audioStatus.textContent = "Audio couldn’t play. Read the directions above instead.";
        }
        resetListenButton();
      };

      window.speechSynthesis.speak(utterance);
      listenButton.textContent = "Stop reading";
      listenButton.setAttribute("aria-pressed", "true");
      if (helperCopy instanceof HTMLElement) {
        helperCopy.textContent = "Rooty is reading the directions aloud.";
      }
    });
  } else if (listenButton instanceof HTMLButtonElement) {
    listenButton.remove();
  }
}
