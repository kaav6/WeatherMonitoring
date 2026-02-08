const CITY_NAMES_RU = {
    "Moscow": "Москва",
    "Saint Petersburg": "Санкт-Петербург",
    "Novosibirsk": "Новосибирск",
    "Yekaterinburg": "Екатеринбург",
    "Kazan": "Казань"
};

const WEATHER_DESCRIPTIONS = {
    0: "Ясно",
    1: "Преимущественно ясно",
    2: "Переменная облачность",
    3: "Пасмурно",
    45: "Туман",
    48: "Изморозь",
    51: "Лёгкая морось",
    53: "Морось",
    55: "Сильная морось",
    61: "Небольшой дождь",
    63: "Дождь",
    65: "Сильный дождь",
    71: "Небольшой снег",
    73: "Снег",
    75: "Сильный снег",
    80: "Ливень",
    81: "Сильный ливень",
    95: "Гроза",
    96: "Гроза с градом"
};

let tempChart = null;

function getTempClass(temp) {
    if (temp > 35) return "temp-hot";
    if (temp > 15) return "temp-warm";
    if (temp > -10) return "temp-cold";
    return "temp-freezing";
}

function formatTime(isoStr) {
    const d = new Date(isoStr);
    return d.toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" });
}

function formatDateTime(isoStr) {
    const d = new Date(isoStr);
    return d.toLocaleString("ru-RU", {
        day: "2-digit", month: "2-digit",
        hour: "2-digit", minute: "2-digit"
    });
}

function getWeatherDesc(code) {
    return WEATHER_DESCRIPTIONS[code] || "Неизвестно";
}

function renderCards(data) {
    const container = document.getElementById("weather-cards");
    if (!data || data.length === 0) {
        container.innerHTML = '<p class="loading">Нет данных. Ожидание сбора...</p>';
        return;
    }

    container.innerHTML = data.map(item => `
        <div class="weather-card">
            <div class="city-name">${CITY_NAMES_RU[item.city] || item.city}</div>
            <div class="temperature ${getTempClass(item.temperature)}">${item.temperature.toFixed(1)}°C</div>
            <div class="details">
                <div class="detail-item">Влажность: <span>${item.humidity != null ? item.humidity.toFixed(0) + "%" : "—"}</span></div>
                <div class="detail-item">Ветер: <span>${item.wind_speed.toFixed(1)} м/с</span></div>
                <div class="detail-item">Давление: <span>${item.pressure != null ? item.pressure.toFixed(0) + " гПа" : "—"}</span></div>
                <div class="detail-item">Погода: <span>${getWeatherDesc(item.weather_code)}</span></div>
            </div>
            <div class="recorded-time">${formatDateTime(item.recorded_at)}</div>
        </div>
    `).join("");
}

async function fetchCurrent() {
    try {
        const resp = await fetch("/api/current");
        const data = await resp.json();
        renderCards(data);
        document.getElementById("last-update").textContent =
            "Обновлено: " + new Date().toLocaleTimeString("ru-RU");
    } catch (err) {
        console.error("Error fetching current weather:", err);
    }
}

async function fetchHistory(city) {
    try {
        const resp = await fetch(`/api/history?city=${encodeURIComponent(city)}&hours=24`);
        const data = await resp.json();
        renderChart(data, city);
    } catch (err) {
        console.error("Error fetching history:", err);
    }
}

function renderChart(data, city) {
    const ctx = document.getElementById("temp-chart").getContext("2d");

    if (tempChart) {
        tempChart.destroy();
    }

    const labels = data.map(d => formatTime(d.recorded_at));
    const temps = data.map(d => d.temperature);

    tempChart = new Chart(ctx, {
        type: "line",
        data: {
            labels: labels,
            datasets: [{
                label: `Температура — ${CITY_NAMES_RU[city] || city}`,
                data: temps,
                borderColor: "#38bdf8",
                backgroundColor: "rgba(56, 189, 248, 0.1)",
                fill: true,
                tension: 0.3,
                pointRadius: 3,
                pointBackgroundColor: "#38bdf8"
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: "#94a3b8" }
                }
            },
            scales: {
                x: {
                    ticks: { color: "#64748b", maxTicksLimit: 12 },
                    grid: { color: "#1e293b" }
                },
                y: {
                    ticks: {
                        color: "#64748b",
                        callback: v => v + "°C"
                    },
                    grid: { color: "#1e293b" }
                }
            }
        }
    });
}

document.getElementById("city-select").addEventListener("change", (e) => {
    fetchHistory(e.target.value);
});

fetchCurrent();
fetchHistory("Moscow");

setInterval(() => {
    fetchCurrent();
    const city = document.getElementById("city-select").value;
    fetchHistory(city);
}, 30000);
