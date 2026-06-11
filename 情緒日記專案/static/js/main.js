const emotionPalette = ["#C4714A", "#9CAF88", "#D4A5A5", "#8B5A2B", "#E8956A", "#9E9E8E"];

function setupDiaryEnhancements() {
  const textarea = document.querySelector("#content");
  const counter = document.querySelector("#charCounter");
  const promptButtons = document.querySelectorAll("[data-prompt]");
  if (!textarea) return;

  function updateCounter() {
    if (!counter) return;
    counter.textContent = textarea.value.length ? `${textarea.value.length} 字` : "開始書寫...";
    counter.style.color = textarea.value.length > 500 ? "#C4714A" : "#9E9E8E";
  }

  textarea.addEventListener("input", updateCounter);
  promptButtons.forEach((button) => {
    button.addEventListener("click", () => {
      textarea.value = button.dataset.prompt || "";
      textarea.focus();
      updateCounter();
    });
  });
  updateCounter();
}

function setupMockPlayer() {
  const rows = document.querySelectorAll(".track-row");
  const title = document.querySelector(".player-box strong");
  const artist = document.querySelector(".player-box small");
  const spotifyAction = document.querySelector(".spotify-action");
  rows.forEach((row) => {
    row.addEventListener("click", () => {
      rows.forEach((item) => item.classList.remove("is-current"));
      row.classList.add("is-current");
      const rowTitle = row.querySelector("strong");
      const rowArtist = row.querySelector("small");
      if (title) title.textContent = row.dataset.title || rowTitle.childNodes[0].textContent.trim();
      if (artist) artist.textContent = row.dataset.artist || rowArtist.textContent.trim();
      if (spotifyAction && row.dataset.url) spotifyAction.href = row.dataset.url;
    });
  });
}

function setupDiaryCarousel() {
  const carousel = document.querySelector("[data-diary-carousel]");
  if (!carousel) return;

  const track = carousel.querySelector(".diary-carousel-track");
  const cards = Array.from(carousel.querySelectorAll("[data-diary-card]"));
  const previous = document.querySelector("[data-diary-prev]");
  const next = document.querySelector("[data-diary-next]");
  const dots = Array.from(document.querySelectorAll("[data-diary-dots] button"));
  const indexLabel = document.querySelector("[data-diary-index]");
  if (!track || !cards.length) return;

  let currentIndex = 0;
  let flipTimer;

  function setActive(index, direction = 0) {
    const nextIndex = Math.max(0, Math.min(index, cards.length - 1));
    if (nextIndex !== currentIndex || direction) {
      carousel.classList.remove("is-flipping-forward", "is-flipping-back");
      carousel.classList.add(direction < 0 ? "is-flipping-back" : "is-flipping-forward");
      clearTimeout(flipTimer);
      flipTimer = setTimeout(() => {
        carousel.classList.remove("is-flipping-forward", "is-flipping-back");
      }, 460);
    }
    currentIndex = nextIndex;
    cards.forEach((card, cardIndex) => {
      card.classList.toggle("is-active", cardIndex === currentIndex);
      card.classList.toggle("is-before", cardIndex < currentIndex);
      card.classList.toggle("is-after", cardIndex > currentIndex);
    });
    dots.forEach((dot, dotIndex) => dot.classList.toggle("is-active", dotIndex === currentIndex));
    if (indexLabel) indexLabel.textContent = `${currentIndex + 1}`;
    if (previous) {
      previous.classList.toggle("is-disabled", currentIndex === 0);
      previous.disabled = currentIndex === 0;
    }
    if (next) {
      next.classList.toggle("is-disabled", currentIndex === cards.length - 1);
      next.disabled = currentIndex === cards.length - 1;
    }
  }

  function goTo(index) {
    const targetIndex = Math.max(0, Math.min(index, cards.length - 1));
    const direction = targetIndex - currentIndex;
    const target = cards[targetIndex];
    setActive(targetIndex, direction);
    target.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "start" });
  }

  previous?.addEventListener("click", () => goTo(currentIndex - 1));
  next?.addEventListener("click", () => goTo(currentIndex + 1));
  dots.forEach((dot, index) => dot.addEventListener("click", () => goTo(index)));

  track.addEventListener("scroll", () => {
    const closest = cards.reduce(
      (best, card, index) => {
        const distance = Math.abs(card.offsetLeft - track.scrollLeft);
        return distance < best.distance ? { index, distance } : best;
      },
      { index: 0, distance: Infinity }
    );
    setActive(closest.index, closest.index - currentIndex);
  }, { passive: true });

  setActive(0);
}

function setupBreathing() {
  const timer = document.querySelector("#breathTimer");
  const cue = document.querySelector("#breathCue");
  const restart = document.querySelector("#restartBreath");
  const startButton = document.querySelector("#startBreath");
  const orb = document.querySelector(".breath-orb");
  const orbIcon = document.querySelector(".breath-orb span");
  const modeButtons = Array.from(document.querySelectorAll("[data-breath-mode]"));
  if (!timer || !cue || !restart) return;

  const defaultPhases = [
    { label: "吸氣", seconds: 4, state: "inhale", icon: "💨" },
    { label: "憋住", seconds: 7, state: "hold", icon: "🌕" },
    { label: "呼氣", seconds: 8, state: "exhale", icon: "🍃" },
  ];

  let activeMode = modeButtons.find((button) => button.classList.contains("is-active")) || modeButtons[0];
  let phases = parseModePhases(activeMode) || defaultPhases;
  let phaseIndex = 0;
  let phaseRemaining = phases[0].seconds;
  let intervalId;
  let isRunning = false;
  let hasStarted = false;

  function parseModePhases(button) {
    if (!button?.dataset.phases) return null;
    return button.dataset.phases.split(",").map((part) => {
      const [label, seconds, state, icon] = part.split(":");
      return { label, seconds: Number(seconds), state, icon };
    }).filter((phase) => phase.label && Number.isFinite(phase.seconds));
  }

  function updatePlayButton() {
    if (!startButton) return;
    startButton.textContent = isRunning ? "Ⅱ" : "▶";
    startButton.setAttribute("aria-label", isRunning ? "暫停呼吸" : "開始呼吸");
    startButton.classList.toggle("is-paused", !isRunning && hasStarted);
  }

  function applyPhase() {
    const phase = phases[phaseIndex];
    cue.textContent = phase.label;
    timer.textContent = phaseRemaining;
    if (orbIcon) orbIcon.textContent = phase.icon || "🌿";
    if (orb) {
      orb.dataset.phase = phase.state || "inhale";
      orb.style.removeProperty("--breath-active-color");
    }
  }

  function advancePhase() {
    phaseIndex = (phaseIndex + 1) % phases.length;
    phaseRemaining = phases[phaseIndex].seconds;
    applyPhase();
  }

  function tick() {
    applyPhase();
    phaseRemaining -= 1;
    if (phaseRemaining <= 0) advancePhase();
  }

  function runInterval() {
    clearInterval(intervalId);
    isRunning = true;
    hasStarted = true;
    tick();
    intervalId = setInterval(tick, 1000);
    updatePlayButton();
  }

  function start() {
    phaseIndex = 0;
    phaseRemaining = phases[0].seconds;
    runInterval();
  }

  function pause() {
    clearInterval(intervalId);
    isRunning = false;
    cue.textContent = "暫停";
    updatePlayButton();
  }

  function togglePlayPause() {
    if (isRunning) {
      pause();
      return;
    }
    if (!hasStarted) {
      start();
      return;
    }
    runInterval();
  }

  function selectMode(button) {
    activeMode = button;
    modeButtons.forEach((item) => item.classList.toggle("is-active", item === button));
    phases = parseModePhases(button) || defaultPhases;
    clearInterval(intervalId);
    isRunning = false;
    hasStarted = false;
    phaseIndex = 0;
    phaseRemaining = phases[0].seconds;
    applyPhase();
    updatePlayButton();
  }

  restart.addEventListener("click", start);
  if (startButton) startButton.addEventListener("click", togglePlayPause);
  modeButtons.forEach((button) => button.addEventListener("click", () => selectMode(button)));
  if (!startButton) start();
  applyPhase();
  updatePlayButton();
}

async function setupDashboardCharts() {
  const lineCanvas = document.querySelector("#weeklyChart");
  const pieCanvas = document.querySelector("#emotionPie");
  if (!lineCanvas || !pieCanvas || typeof Chart === "undefined") return;

  const response = await fetch("/api/dashboard-data");
  const data = await response.json();

  new Chart(lineCanvas, {
    type: "line",
    data: {
      labels: data.line.labels,
      datasets: [{
        label: "情緒分數",
        data: data.line.scores,
        borderColor: "#C4714A",
        backgroundColor: "rgba(196, 113, 74, 0.12)",
        fill: false,
        tension: 0.42,
        borderWidth: 3,
        pointBackgroundColor: "#C4714A",
        pointBorderWidth: 0,
        pointRadius: 4,
        pointHoverRadius: 6
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      interaction: { intersect: false, mode: "index" },
      scales: {
        y: {
          min: 0,
          max: 100,
          ticks: { stepSize: 25, color: "#9E9E8E", font: { family: "Lato", size: 12 } },
          border: { display: false },
          grid: { color: "rgba(196, 113, 74, 0.09)", borderDash: [4, 4] }
        },
        x: {
          ticks: { color: "#9E9E8E", font: { family: "Lato", size: 12 } },
          border: { display: false },
          grid: { color: "rgba(196, 113, 74, 0.06)", borderDash: [4, 4] }
        }
      }
    }
  });

  new Chart(pieCanvas, {
    type: "doughnut",
    data: {
      labels: data.pie.labels,
      datasets: [{
        data: data.pie.counts,
        backgroundColor: data.pie.colors || emotionPalette,
        borderWidth: 0
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "62%",
      plugins: {
        legend: { display: false },
        tooltip: { enabled: true }
      }
    }
  });
}

setupBreathing();
setupDashboardCharts();
setupDiaryEnhancements();
setupMockPlayer();
setupDiaryCarousel();
