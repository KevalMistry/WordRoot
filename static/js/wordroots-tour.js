(() => {
  const body = document.body;
  const launcher = document.querySelector("[data-tour-launcher]");
  const inviteBackdrop = document.querySelector("[data-tour-invite-backdrop]");
  const invite = document.querySelector("[data-tour-invite]");
  const inviteError = document.querySelector("[data-tour-invite-error]");
  const choiceForm = document.querySelector("[data-tour-choice-form]");
  const previewForm = document.querySelector("[data-tour-preview-form]");
  const startButton = document.querySelector("[data-tour-start]");
  const declineButton = document.querySelector("[data-tour-decline]");
  const masks = document.querySelector("[data-tour-masks]");
  const panel = document.querySelector("[data-tour-panel]");

  if (
    !(body instanceof HTMLBodyElement) ||
    !(launcher instanceof HTMLButtonElement) ||
    !(inviteBackdrop instanceof HTMLElement) ||
    !(invite instanceof HTMLElement) ||
    !(masks instanceof HTMLElement) ||
    !(panel instanceof HTMLElement)
  ) {
    return;
  }

  const TOUR_STATE_KEY = "wordroots-tour-state-v1";
  const VISITOR_PROMPT_KEY = "wordroots-tour-prompted-v1";
  const TOUR_STATE_VERSION = 1;
  const trailOrder = ["phonics", "grammar", "reading", "word-play"];
  const maskParts = ["top", "right", "bottom", "left"].map((position) =>
    masks.querySelector(`[data-tour-mask="${position}"]`)
  );
  const message = panel.querySelector("[data-tour-message]");
  const progress = panel.querySelector("[data-tour-progress]");
  const backButton = panel.querySelector("[data-tour-back]");
  const skipButton = panel.querySelector("[data-tour-skip]");
  const nextButton = panel.querySelector("[data-tour-next]");
  const replayButton = panel.querySelector("[data-tour-replay]");
  let highlightedElement = null;
  let currentSteps = [];
  let promptWasHandled = false;
  const inertStates = new Map();

  const TOUR_VOICE_BASE = body.dataset.tourVoiceBase || "/static/Rooty_Voices/";
  const tourVoiceFiles = {
    "home.nav": "Home.nav.mp3",
    "home.welcome": "Home.welcome.mp3",
    "home.trails": "Home.trails.mp3",
    "home.library": "Home.library.mp3",
    "video_course.intro": "Home.video.mp3",
    "home.about": "Home.about.mp3",
    "home.parent_notes": "Home.parents_notes.mp3",
    "home.founder": "Home.founder.mp3",
    "home.how": "Home.how.mp3",
    "home.visit": "Home.visit.mp3",
    "home.footer": "Home.footer.mp3",
    "grammar_list.nav": "grammar_list.nav.mp3",
    "grammar_list.heading": "grammar_list.heading.mp3",
    "grammar_list.pick": "grammar_list.pick.mp3",
    "activity.nav": "activity.nav.mp3",
    "activity.rooty_helper": "activity.rooty_helper.mp3",
    "activity.title": "activity.title.mp3",
    "activity.instructions": "activity.instruction.mp3",
    "activity.area": "activity.area.mp3",
    "activity.progress": "activity.progress.mp3",
    "about.intro": "about.intro.mp3",
    "blog_list.intro": "blog_list.intro.mp3",
    "blog_detail.intro": "blog_detail.intro.mp3",
    "login.heading": "login.heading.mp3",
    "login.form": "login.form.mp3",
    "info.nav": "info.nav.mp3",
    "info.footer": "footer.nav.mp3",
    "tour.complete": "tour.complete.mp3",
    "tour.fallback": "tour.fallback.mp3",
  };
  const tourAudio = new Audio();
  tourAudio.preload = "auto";
  let currentTourVoiceId = null;
  let pendingTourVoiceId = null;

  function stopTourAudio() {
    tourAudio.pause();
    tourAudio.removeAttribute("src");
    tourAudio.load();
    currentTourVoiceId = null;
    pendingTourVoiceId = null;
  }

  function restoreNextLabel() {
    if (!(nextButton instanceof HTMLButtonElement)) return;
    const state = readStoredState();
    nextButton.innerHTML = state?.phase === "complete"
      ? 'Finish tour <span aria-hidden="true">✓</span>'
      : 'Next <span aria-hidden="true">→</span>';
  }

  function showBlockedAudioLabel() {
    if (!(nextButton instanceof HTMLButtonElement)) return;
    nextButton.innerHTML = 'Play voice <span aria-hidden="true">🔊</span>';
  }

  function playTourAudio(id, options = {}) {
    const force = options.force === true;
    const fileName = tourVoiceFiles[id];
    if (!fileName) {
      stopTourAudio();
      restoreNextLabel();
      if (replayButton instanceof HTMLButtonElement) {
        replayButton.hidden = true;
      }
      return;
    }
    if (replayButton instanceof HTMLButtonElement) {
      replayButton.hidden = false;
    }
    const src = `${TOUR_VOICE_BASE}${fileName}`;
    if (!force && currentTourVoiceId === id && !tourAudio.paused) {
      return;
    }
    if (force && currentTourVoiceId === id && tourAudio.src) {
      tourAudio.pause();
      tourAudio.currentTime = 0;
      const replayPromise = tourAudio.play();
      if (replayPromise && typeof replayPromise.then === "function") {
        replayPromise.then(() => {
          if (currentTourVoiceId === id) {
            pendingTourVoiceId = null;
            restoreNextLabel();
          }
        }).catch(() => {
          pendingTourVoiceId = id;
          showBlockedAudioLabel();
        });
      }
      return;
    }
    currentTourVoiceId = id;
    pendingTourVoiceId = null;
    tourAudio.pause();
    tourAudio.currentTime = 0;
    tourAudio.src = src;
    const playPromise = tourAudio.play();
    if (playPromise && typeof playPromise.then === "function") {
      playPromise.then(() => {
        if (currentTourVoiceId === id) {
          pendingTourVoiceId = null;
          restoreNextLabel();
        }
      }).catch(() => {
        // Autoplay can be blocked on cross-page loads; keep the text visible.
        pendingTourVoiceId = id;
        showBlockedAudioLabel();
      });
    }
  }

  function setBackgroundInert(activeDialog) {
    for (const child of body.children) {
      if (child === activeDialog || child.contains(activeDialog)) {
        continue;
      }
      if (!inertStates.has(child)) {
        inertStates.set(child, child.inert);
      }
      child.inert = true;
    }
  }

  function restoreBackgroundInert() {
    for (const [element, wasInert] of inertStates) {
      element.inert = wasInert;
    }
    inertStates.clear();
  }

  function readStoredState() {
    try {
      const state = JSON.parse(sessionStorage.getItem(TOUR_STATE_KEY) || "null");
      return state?.version === TOUR_STATE_VERSION && state.active ? state : null;
    } catch {
      return null;
    }
  }

  function saveState(state) {
    try {
      sessionStorage.setItem(TOUR_STATE_KEY, JSON.stringify(state));
      return true;
    } catch {
      return false;
    }
  }

  function clearStoredState() {
    try {
      sessionStorage.removeItem(TOUR_STATE_KEY);
    } catch {
      return;
    }
  }

  function localPath(value) {
    if (!value) {
      return null;
    }
    try {
      const url = new URL(value, window.location.origin);
      if (url.origin !== window.location.origin) {
        return null;
      }
      return `${url.pathname}${url.search}${url.hash}`;
    } catch {
      return null;
    }
  }

  function collectTourPages() {
    const activityPages = [];
    for (const trail of trailOrder) {
      const link = document.querySelector(
        `[data-library-category="${trail}"] .library-links a[href]`
      );
      const path = link ? localPath(link.href) : null;
      if (path) {
        const pathname = new URL(path, window.location.origin).pathname;
        const kind = trail === "grammar" && pathname.startsWith("/grammar/")
          ? "grammar-list"
          : "activity";
        activityPages.push({ trail, path, kind });
      }
    }

    const homePath = localPath(body.dataset.tourHomeUrl);
    const blogSectionPath = homePath
      ? `${homePath.split("#", 1)[0]}#blogs`
      : localPath(body.dataset.tourBlogUrl);
    const infoPages = [
      { page: "about", path: localPath(body.dataset.tourAboutUrl) },
      { page: "blog_list", path: blogSectionPath },
    ].filter((item) => item.path);
    if (body.dataset.tourAuthenticated !== "true") {
      const loginPath = localPath(body.dataset.tourLoginUrl);
      if (loginPath) {
        infoPages.push({ page: "login", path: loginPath });
      }
    }

    return { activityPages, infoPages };
  }

  function addBlogDetailPage(state) {
    const currentInfoPage = state.infoPages[state.infoIndex]?.page;
    if (
      state.blogDetailAdded ||
      currentInfoPage !== "blog_list" ||
      !["home", "blog_list"].includes(body.dataset.tourPage)
    ) {
      return;
    }

    state.blogDetailAdded = true;
    const blogListPath = localPath(body.dataset.tourBlogUrl);
    const blogLinksSelector = body.dataset.tourPage === "home"
      ? '[data-tour-target="home-blogs"] .news-content a[href]'
      : ".news-section-3 .news-content a[href]";
    const link = [...document.querySelectorAll(blogLinksSelector)]
      .find((item) => localPath(item.href) !== blogListPath);
    const path = link ? localPath(link.href) : null;
    if (path && !state.infoPages.some((item) => item.path === path)) {
      state.infoPages.splice(state.infoIndex + 1, 0, {
        page: "blog_detail",
        path,
      });
    }
    saveState(state);
  }

  async function registerTourPreviewPaths(paths) {
    if (body.dataset.tourAuthenticated === "true" || !paths.length) {
      return;
    }
    if (!(previewForm instanceof HTMLFormElement)) {
      throw new Error("Tour previews could not be prepared. Please try again.");
    }

    const formData = new FormData(previewForm);
    for (const path of paths) {
      formData.append("activity_paths", path);
    }
    const response = await fetch(previewForm.action, {
      method: "POST",
      body: formData,
      credentials: "same-origin",
      headers: { "X-Requested-With": "XMLHttpRequest" },
    });
    if (!response.ok) {
      throw new Error("Tour previews could not be prepared. Please try again.");
    }
    const result = await response.json();
    if (result.saved !== true) {
      throw new Error("Tour previews could not be prepared. Please try again.");
    }
  }

  function addGrammarDetailPage(state) {
    const currentPage = state.activityPages[state.activityIndex];
    if (
      state.phase !== "activities" ||
      body.dataset.tourPage !== "gramamr_activity_list" ||
      currentPage?.kind !== "grammar-list" ||
      currentPage.detailAdded
    ) {
      return;
    }

    currentPage.detailAdded = true;
    const link = [...document.querySelectorAll(".activities-section a[href]")]
      .find((item) => /\/(?:grammar\/activity|dragdrop|pick-activity)\//.test(item.pathname));
    const path = link ? localPath(link.href) : null;
    if (path && !state.activityPages.some((item) => item.path === path)) {
      state.activityPages.splice(state.activityIndex + 1, 0, {
        trail: "grammar",
        path,
        kind: "activity",
      });
    }
    saveState(state);
  }

  function createTourState() {
    return {
      version: TOUR_STATE_VERSION,
      active: true,
      phase: "home",
      activityPages: [],
      activityIndex: 0,
      infoPages: [],
      infoIndex: 0,
      stepIndex: 0,
      history: [],
      pagesCollected: false,
      blogDetailAdded: false,
    };
  }

  function collectPagesIfNeeded(state) {
    if (state.phase !== "home" || state.pagesCollected || body.dataset.tourPage !== "home") {
      return;
    }
    Object.assign(state, collectTourPages());
    state.pagesCollected = true;
    saveState(state);
  }

  function addStep(steps, selector, id, text) {
    const element = document.querySelector(selector);
    if (element && element.getClientRects().length > 0) {
      steps.push({ id, element, text });
    }
  }

  function firstVisibleInstruction() {
    const selectors = [
      "[data-activity-instructions]",
      ".activity-instruction",
      ".activity-description",
      ".activity-subtitle",
      ".quiz-subtitle",
      ".reading-subtitle",
      ".instruction-text",
    ];
    for (const selector of selectors) {
      const element = document.querySelector(selector);
      if (element?.getClientRects().length && element.textContent.trim()) {
        return element;
      }
    }
    return null;
  }

  function getPageSteps(state) {
    const steps = [];
    if (state.phase === "home") {
      addStep(steps, '[data-tour-target="site-navigation"]', "home.nav", "This menu helps you return home, find lessons, and learn more about WordRoots.");
      addStep(steps, '[data-tour-target="home-welcome"]', "home.welcome", "Welcome! Start here to discover what WordRoots is all about.");
      addStep(steps, '[data-tour-target="home-trails"]', "home.trails", "Choose a trail: phonics, grammar, reading, or word play.");
      addStep(steps, '[data-tour-target="home-library"]', "home.library", "Open a trail to see the lessons available to you. Choose a lesson title to begin.");
      addStep(steps, '[data-tour-target="home-video-courses"]', "video_course.intro", "Here you can watch fun video lessons with Rooty. Pick a video and learn at your own pace.");
      addStep(steps, '[data-tour-target="home-blogs"]', "blog_list.intro", "Here you can explore WordRoots stories and updates. Choose a card to read more.");
      addStep(steps, '[data-tour-target="home-about"]', "home.about", "Here you can learn about WordRoots and how we help little learners grow.");
      addStep(steps, '[data-tour-target="home-parent-notes"]', "home.parent_notes", "Grown-ups can see what families are saying about their learning experience.");
      addStep(steps, '[data-tour-target="home-founder"]', "home.founder", "Meet the people and purpose behind WordRoots.");
      addStep(steps, '[data-tour-target="home-how"]', "home.how", "The three simple steps: choose, play, and celebrate each little win.");
      addStep(steps, '[data-tour-target="home-visit"]', "home.visit", "Grown-ups can contact the WordRoots team here.");
      addStep(steps, '[data-tour-target="home-footer"]', "home.footer", "That’s the home page! Next, I’ll show you a sample lesson from each trail.");
      return steps;
    }

    if (state.phase === "activities") {
      if (body.dataset.tourPage === "gramamr_activity_list") {
        addStep(steps, '[data-tour-target="site-navigation"]', "grammar_list.nav", "Use the menu whenever you want to head back to the home page.");
        addStep(steps, ".activities-heading", "grammar_list.heading", "This page groups grammar lessons by topic.");
        addStep(steps, ".activities-section .activity-list-group a", "grammar_list.pick", "Choose a grammar activity here. I’ll show you how one works next.");
        return steps;
      }
      addStep(steps, '[data-tour-target="site-navigation"]', "activity.nav", "Use the menu whenever you want to head back to the home page.");
      addStep(steps, "[data-rooty-activity-helper]", "activity.rooty_helper", "I’m Rooty! I can help with directions. If you see “Hear directions,” tap it to listen.");
      addStep(steps, "main h1", "activity.title", "This title tells you which lesson you’re exploring.");
      const instruction = firstVisibleInstruction();
      if (instruction) {
        steps.push({
          id: "activity.instructions",
          element: instruction,
          text: "Start by reading or listening to these directions. They explain what to do in this activity.",
        });
      }
      addStep(
        steps,
        ".program-details-section:not(.break-div), .reading-section, .activity-details-section",
        "activity.area",
        "This is the activity area. Follow the directions, try the questions, and take your time.",
      );
      addStep(steps, ".wordroots-progress-card", "activity.progress", "Signed-in learners can save a finished activity to their trail here.");
      return steps;
    }

    if (state.phase === "info") {
      if (
        state.infoPages[state.infoIndex]?.page === "blog_list" &&
        body.dataset.tourPage === "home"
      ) {
        addStep(steps, '[data-tour-target="home-blogs"]', "blog_list.intro", "Here you can explore WordRoots stories and updates. Choose a card to read more.");
      } else if (body.dataset.tourPage === "about") {
        addStep(steps, '[data-tour-target="about-page"]', "about.intro", "This page shares the story and learning approach behind WordRoots.");
      } else if (body.dataset.tourPage === "blog_list") {
        addStep(steps, '[data-tour-target="blog-page"]', "blog_list.intro", "Here you can browse WordRoots news and stories. Choose a card to read more.");
      } else if (body.dataset.tourPage === "blog_detail") {
        addStep(steps, '[data-tour-target="blog-page"]', "blog_detail.intro", "This is a full story. Use “Back to Blog List” when you’re ready to choose another.");
      } else if (body.dataset.tourPage === "login") {
        addStep(steps, ".auth-form-heading", "login.heading", "Learners sign in here with the username and password provided by their learning centre.");
        addStep(steps, ".auth-form", "login.form", "After signing in, learners can open the lessons and activities assigned to their account.");
      }
      addStep(steps, '[data-tour-target="site-navigation"]', "info.nav", "The main menu is always here if you want to go somewhere else.");
      addStep(steps, ".site-footer", "info.footer", "You can find social links and return to the top from the footer.");
    }
    return steps;
  }

  function currentPath() {
    return `${window.location.pathname}${window.location.search}${window.location.hash}`;
  }

  function rememberCurrentPage(state) {
    state.history.push({
      path: currentPath(),
      phase: state.phase,
      activityIndex: state.activityIndex,
      infoIndex: state.infoIndex,
      stepIndex: state.stepIndex,
    });
  }

  function navigateTo(state, path) {
    const safePath = localPath(path);
    if (!safePath) {
      finishTour();
      return;
    }
    rememberCurrentPage(state);
    saveState(state);
    window.location.assign(safePath);
  }

  function beginInformationPages(state) {
    if (state.infoPages.length) {
      state.phase = "info";
      state.infoIndex = 0;
      state.stepIndex = 0;
      navigateTo(state, state.infoPages[0].path);
      return;
    }
    state.phase = "complete";
    state.stepIndex = 0;
    saveState(state);
    renderStep(state);
  }

  function advanceToNextPage(state) {
    if (state.phase === "home") {
      if (state.activityPages.length) {
        state.phase = "activities";
        state.activityIndex = 0;
        state.stepIndex = 0;
        navigateTo(state, state.activityPages[0].path);
        return;
      }
      beginInformationPages(state);
      return;
    }

    if (state.phase === "activities") {
      state.activityIndex += 1;
      state.stepIndex = 0;
      if (state.activityIndex < state.activityPages.length) {
        navigateTo(state, state.activityPages[state.activityIndex].path);
        return;
      }
      beginInformationPages(state);
      return;
    }

    if (state.phase === "info") {
      state.infoIndex += 1;
      state.stepIndex = 0;
      if (state.infoIndex < state.infoPages.length) {
        navigateTo(state, state.infoPages[state.infoIndex].path);
        return;
      }
      state.phase = "complete";
      state.stepIndex = 0;
      saveState(state);
      renderStep(state);
      return;
    }

    finishTour();
  }

  function setMaskRect(element, left, top, width, height) {
    if (!(element instanceof HTMLElement)) {
      return;
    }
    Object.assign(element.style, {
      left: `${left}px`,
      top: `${top}px`,
      width: `${Math.max(0, width)}px`,
      height: `${Math.max(0, height)}px`,
    });
  }

  function updateSpotlight(target) {
    if (maskParts.some((element) => !(element instanceof HTMLElement))) {
      return;
    }
    const width = window.innerWidth;
    const height = window.innerHeight;
    if (!target) {
      setMaskRect(maskParts[0], 0, 0, width, height);
      setMaskRect(maskParts[1], 0, 0, 0, 0);
      setMaskRect(maskParts[2], 0, height, 0, 0);
      setMaskRect(maskParts[3], 0, 0, 0, 0);
      return;
    }

    const rect = target.getBoundingClientRect();
    const left = Math.max(0, Math.min(rect.left, width));
    const right = Math.max(left, Math.min(rect.right, width));
    const top = Math.max(0, Math.min(rect.top, height));
    const bottom = Math.max(top, Math.min(rect.bottom, height));
    setMaskRect(maskParts[0], 0, 0, width, top);
    setMaskRect(maskParts[1], right, top, width - right, bottom - top);
    setMaskRect(maskParts[2], 0, bottom, width, height - bottom);
    setMaskRect(maskParts[3], 0, top, left, bottom - top);
  }

  function positionPanel(target) {
    if (window.innerWidth <= 700) {
      panel.style.left = "12px";
      panel.style.top = "auto";
      panel.style.bottom = "12px";
      return;
    }

    panel.style.bottom = "auto";
    const panelWidth = panel.offsetWidth;
    const panelHeight = panel.offsetHeight;
    if (!target) {
      panel.style.left = `${Math.max(16, (window.innerWidth - panelWidth) / 2)}px`;
      panel.style.top = `${Math.max(16, (window.innerHeight - panelHeight) / 2)}px`;
      return;
    }

    const rect = target.getBoundingClientRect();
    if (rect.width > window.innerWidth * 0.62) {
      const centeredLeft = Math.max(16, (window.innerWidth - panelWidth) / 2);
      const belowTarget = rect.bottom + 18;
      panel.style.left = `${centeredLeft}px`;
      panel.style.top = `${
        belowTarget + panelHeight <= window.innerHeight - 16
          ? belowTarget
          : Math.max(16, window.innerHeight - panelHeight - 16)
      }px`;
      return;
    }

    const rightCandidate = rect.right + 18;
    const left = rightCandidate + panelWidth <= window.innerWidth - 16
      ? rightCandidate
      : Math.max(16, rect.left - panelWidth - 18);
    const top = Math.min(
      Math.max(16, rect.top),
      Math.max(16, window.innerHeight - panelHeight - 16),
    );
    panel.style.left = `${left}px`;
    panel.style.top = `${top}px`;
  }

  function clearHighlight() {
    highlightedElement?.classList.remove("wordroots-tour-highlight");
    highlightedElement = null;
  }

  function renderStep(state) {
    collectPagesIfNeeded(state);
    if (state.phase === "activities") {
      addGrammarDetailPage(state);
    }
    if (state.phase === "info") {
      addBlogDetailPage(state);
    }
    currentSteps = state.phase === "complete"
      ? [{ id: "tour.complete", element: null, text: "You’ve explored the main WordRoots pages and learning trails. You can take the tour again anytime with the Rooty button." }]
      : getPageSteps(state);

    if (!currentSteps.length) {
      currentSteps = [{
        id: "tour.fallback",
        element: document.querySelector("main"),
        text: "Here’s the main content on this page. Use the Rooty button anytime to take the tour again.",
      }];
    }
    state.stepIndex = Math.min(Math.max(0, state.stepIndex), currentSteps.length - 1);
    saveState(state);

    const step = currentSteps[state.stepIndex];
    clearHighlight();
    masks.hidden = false;
    panel.hidden = false;
    body.classList.add("wordroots-tour-active");
    setBackgroundInert(panel);
    if (step.element instanceof HTMLElement) {
      highlightedElement = step.element;
      highlightedElement.classList.add("wordroots-tour-highlight");
      highlightedElement.scrollIntoView({ behavior: "smooth", block: "center", inline: "nearest" });
    }
    message.textContent = step.text;
    playTourAudio(step.id);
    progress.textContent = state.phase === "complete"
      ? "Tour complete"
      : `Step ${state.stepIndex + 1} of ${currentSteps.length}`;
    backButton.disabled = state.stepIndex === 0 && state.history.length === 0;
    nextButton.innerHTML = state.phase === "complete"
      ? "Finish tour <span aria-hidden=\"true\">✓</span>"
      : "Next <span aria-hidden=\"true\">→</span>";

    requestAnimationFrame(() => {
      updateSpotlight(step.element);
      positionPanel(step.element);
      nextButton.focus({ preventScroll: true });
    });
  }

  function finishTour() {
    clearHighlight();
    clearStoredState();
    currentSteps = [];
    stopTourAudio();
    masks.hidden = true;
    panel.hidden = true;
    body.classList.remove("wordroots-tour-active");
    restoreBackgroundInert();
    launcher.focus({ preventScroll: true });
  }

  function previousStep(state) {
    if (state.stepIndex > 0) {
      state.stepIndex -= 1;
      renderStep(state);
      return;
    }

    const previous = state.history.pop();
    if (!previous) {
      renderStep(state);
      return;
    }
    state.phase = previous.phase;
    state.activityIndex = previous.activityIndex;
    state.infoIndex = previous.infoIndex;
    state.stepIndex = previous.stepIndex;
    saveState(state);
    window.location.assign(localPath(previous.path));
  }

  async function nextStep() {
    const state = readStoredState();
    if (!state) {
      finishTour();
      return;
    }
    if (state.phase === "complete") {
      finishTour();
      return;
    }
    if (state.stepIndex < currentSteps.length - 1) {
      state.stepIndex += 1;
      renderStep(state);
      return;
    }
    const currentActivity = state.activityPages[state.activityIndex];
    const nextActivity = state.activityPages[state.activityIndex + 1];
    if (
      state.phase === "activities" &&
      currentActivity?.kind === "grammar-list" &&
      nextActivity?.trail === "grammar"
    ) {
      nextButton.disabled = true;
      try {
        await registerTourPreviewPaths([nextActivity.path]);
      } catch (error) {
        message.textContent = error instanceof Error
          ? error.message
          : "Tour previews could not be prepared. Please try again.";
        return;
      } finally {
        nextButton.disabled = false;
      }
    }
    advanceToNextPage(state);
  }

  async function beginTour() {
    const state = createTourState();
    saveState(state);
    if (body.dataset.tourPage !== "home") {
      window.location.assign(localPath(body.dataset.tourHomeUrl) || "/");
      return;
    }
    collectPagesIfNeeded(state);
    renderStep(state);
    try {
      await registerTourPreviewPaths(
        state.activityPages
          .filter((item) => item.kind === "activity")
          .map((item) => item.path),
      );
    } catch (error) {
      finishTour();
      if (inviteError instanceof HTMLElement) {
        inviteError.textContent = error instanceof Error
          ? error.message
          : "Tour previews could not be prepared. Please try again.";
        inviteError.hidden = false;
      }
      showInvite();
    }
  }

  async function savePromptChoice() {
    if (body.dataset.tourAuthenticated !== "true") {
      try {
        localStorage.setItem(VISITOR_PROMPT_KEY, "true");
      } catch {
        promptWasHandled = true;
      }
      return;
    }

    if (!(choiceForm instanceof HTMLFormElement)) {
      throw new Error("Tour preferences could not be saved.");
    }
    const response = await fetch(choiceForm.action, {
      method: "POST",
      body: new FormData(choiceForm),
      credentials: "same-origin",
      headers: { "X-Requested-With": "XMLHttpRequest" },
    });
    if (!response.ok) {
      throw new Error("Tour preferences could not be saved. Please try again.");
    }
    const result = await response.json();
    if (result.saved !== true) {
      throw new Error("Tour preferences could not be saved. Please try again.");
    }
  }

  async function chooseTour(accepted) {
    if (startButton instanceof HTMLButtonElement) {
      startButton.disabled = true;
    }
    if (declineButton instanceof HTMLButtonElement) {
      declineButton.disabled = true;
    }
    if (inviteError instanceof HTMLElement) {
      inviteError.hidden = true;
      inviteError.textContent = "";
    }

    try {
      await savePromptChoice();
      invite.hidden = true;
      inviteBackdrop.hidden = true;
      restoreBackgroundInert();
      promptWasHandled = true;
      if (accepted) {
        beginTour();
      } else {
        launcher.focus({ preventScroll: true });
      }
    } catch (error) {
      stopTourAudio();
      if (inviteError instanceof HTMLElement) {
        inviteError.textContent = error instanceof Error
          ? error.message
          : "Something went wrong while saving your choice.";
        inviteError.hidden = false;
      }
    } finally {
      if (startButton instanceof HTMLButtonElement) {
        startButton.disabled = false;
      }
      if (declineButton instanceof HTMLButtonElement) {
        declineButton.disabled = false;
      }
    }
  }

  function showInvite() {
    inviteBackdrop.hidden = false;
    invite.hidden = false;
    setBackgroundInert(inviteBackdrop);
    if (startButton instanceof HTMLButtonElement) {
      startButton.focus({ preventScroll: true });
    }
  }

  function shouldAskForTour() {
    if (body.dataset.tourPage !== "home" || readStoredState()) {
      return false;
    }
    if (body.dataset.tourAuthenticated === "true") {
      return body.dataset.tourPrompted !== "true";
    }
    try {
      return localStorage.getItem(VISITOR_PROMPT_KEY) !== "true";
    } catch {
      return !promptWasHandled;
    }
  }

  async function resumeTour(state) {
    collectPagesIfNeeded(state);
    const currentActivity = state.activityPages[state.activityIndex];
    if (
      state.phase === "activities" &&
      body.dataset.tourActivity !== "true" &&
      !(currentActivity?.kind === "grammar-list" && body.dataset.tourPage === "gramamr_activity_list")
    ) {
      finishTour();
      return;
    }
    const isHomeBlogSection =
      state.infoPages[state.infoIndex]?.page === "blog_list" &&
      body.dataset.tourPage === "home";
    if (
      state.phase === "info" &&
      !isHomeBlogSection &&
      !["about", "blog_list", "blog_detail", "login"].includes(body.dataset.tourPage)
    ) {
      finishTour();
      return;
    }
    if (state.phase === "home") {
      renderStep(state);
      try {
        await registerTourPreviewPaths(
          state.activityPages
            .filter((item) => item.kind === "activity")
            .map((item) => item.path),
        );
      } catch {
        finishTour();
        if (inviteError instanceof HTMLElement) {
          inviteError.textContent = "Tour previews could not be prepared. Please try again.";
          inviteError.hidden = false;
        }
        showInvite();
      }
      return;
    }
    renderStep(state);
  }

  document.addEventListener("pointerdown", (event) => {
    if (!pendingTourVoiceId) return;
    const target = event.target;
    if (!(target instanceof Element)) return;
    if (target.closest("[data-tour-next], [data-tour-back], [data-tour-skip], [data-tour-launcher], [data-tour-start], [data-tour-decline], [data-tour-replay]")) {
      return;
    }
    playTourAudio(pendingTourVoiceId, { force: true });
  }, true);

  launcher.addEventListener("click", beginTour);
  nextButton?.addEventListener("click", async () => {
    const state = readStoredState();
    const step = state ? currentSteps[state.stepIndex] : null;
    if (pendingTourVoiceId && step?.id === pendingTourVoiceId) {
      playTourAudio(pendingTourVoiceId, { force: true });
      return;
    }
    await nextStep();
  });
  backButton?.addEventListener("click", () => {
    const state = readStoredState();
    if (state) {
      previousStep(state);
    }
  });
  skipButton?.addEventListener("click", finishTour);
  replayButton?.addEventListener("click", () => {
    const state = readStoredState();
    if (!state) return;
    const step = currentSteps[state.stepIndex];
    if (step?.id) {
      playTourAudio(step.id, { force: true });
    }
  });
  startButton?.addEventListener("click", () => {
    playTourAudio("home.nav");
    chooseTour(true);
  });
  declineButton?.addEventListener("click", () => chooseTour(false));
  window.addEventListener("resize", () => {
    if (!panel.hidden) {
      const step = currentSteps[readStoredState()?.stepIndex || 0];
      updateSpotlight(step?.element || null);
      positionPanel(step?.element || null);
    }
  });
  window.addEventListener("scroll", () => {
    if (!panel.hidden) {
      const step = currentSteps[readStoredState()?.stepIndex || 0];
      updateSpotlight(step?.element || null);
      positionPanel(step?.element || null);
    }
  }, true);
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !panel.hidden) {
      finishTour();
    }
  });

  const state = readStoredState();
  if (state) {
    resumeTour(state);
  } else if (shouldAskForTour()) {
    showInvite();
  }
})();
