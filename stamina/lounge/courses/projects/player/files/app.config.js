// Без переменных окружения — ровно app.json (обычный запуск и сборка APK не меняются).
// MODULE_BASE_URL=/player-module задаёт базовый путь веб-сборки для отсека «Радиорубка» Star Typing.
module.exports = ({ config }) => {
  const baseUrl = (process.env.MODULE_BASE_URL || "").trim().replace(/\/+$/, "");
  if (!baseUrl) return config;
  return {
    ...config,
    web: { ...(config.web || {}), output: "single" },
    experiments: { ...(config.experiments || {}), baseUrl },
  };
};
