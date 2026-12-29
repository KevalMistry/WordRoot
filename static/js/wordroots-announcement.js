(() => {
  const announcement = document.querySelector("[data-announcement-text]");
  if (!(announcement instanceof HTMLElement)) {
    return;
  }

  // Edit these quotes.
  const quotes = [
    "Good morning, little explorer! Big adventures begin with little words.",
    "Big adventures begin with little words.",
    "A little reading every day helps your words grow.",
    "Wind down with a cozy word adventure.",
    "Dream big, little word explorer.",
  ];

  let index = 0;

  function showQuote(nextIndex, animate) {
    const text = quotes[nextIndex];
    if (!text) return;

    if (animate) {
      announcement.classList.remove("is-quote-changing");
      // Restart the animation.
      void announcement.offsetWidth;
      announcement.textContent = text;
      announcement.classList.add("is-quote-changing");
      return;
    }

    announcement.textContent = text;
  }

  // Show the first quote immediately, then rotate so you can preview them.
  showQuote(index, false);
  window.setInterval(() => {
    index = (index + 1) % quotes.length;
    showQuote(index, true);
  }, 4000);
})();
