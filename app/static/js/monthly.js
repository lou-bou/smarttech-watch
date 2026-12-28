// Histogramme empilé : articles publiés par mois et par thème
const monthly = JSON.parse(document.getElementById("monthly-data").textContent);
const css = getComputedStyle(document.documentElement);
new Chart(document.getElementById("monthly"), {
  type: "bar",
  data: {
    labels: monthly.labels,
    datasets: monthly.series.map((s, i) => ({
      label: s.name, data: s.values,
      backgroundColor: css.getPropertyValue("--s" + (i % 4 + 1)).trim(),
      borderColor: "#fff", borderWidth: { top: 2 }, borderSkipped: false, maxBarThickness: 24,
    })),
  },
  options: {
    maintainAspectRatio: false, animation: false,
    interaction: { mode: "index", intersect: false },
    plugins: { legend: { display: false } },
    scales: {
      x: { stacked: true, grid: { display: false }, ticks: { color: "#5c6675" } },
      y: { stacked: true, beginAtZero: true, border: { display: false },
           grid: { color: "#e3e7ed" }, ticks: { precision: 0, color: "#5c6675" } },
    },
  },
});
