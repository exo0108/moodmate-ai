const emotionPalette = ["#C4714A", "#9CAF88", "#D4A5A5", "#8B5A2B", "#E8956A", "#9E9E8E"];

function setupDiaryEnhancements() {
  const textarea = document.querySelector("#content");
  const counter = document.querySelector("#charCounter");
  const promptButtons = document.querySelectorAll("[data-prompt]");
  if (!textarea) return;

  function updateCounter() {
    if (!counter) return;
    counter.textContent = `${textarea.value.length} 字`;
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

function setupBreathing() {
  const timer = document.querySelector("#breathTimer");
  const cue = document.querySelector("#breathCue");
  const restart = document.querySelector("#restartBreath");
  const startButton = document.querySelector("#startBreath");
  if (!timer || !cue || !restart) return;

  let remaining = 60;
  let intervalId;

  function tick() {
    timer.textContent = remaining;
    cue.textContent = Math.floor(remaining / 4) % 2 === 0 ? "吸氣" : "吐氣";
    remaining -= 1;
    if (remaining < 0) {
      clearInterval(intervalId);
      cue.textContent = "完成";
      timer.textContent = "0";
    }
  }

  function start() {
    clearInterval(intervalId);
    remaining = 60;
    tick();
    intervalId = setInterval(tick, 1000);
  }

  restart.addEventListener("click", start);
  if (startButton) startButton.addEventListener("click", start);
  if (!startButton) start();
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
