// Нагрузка для семинара 7. Запуск без установки k6 (через Docker):
//   docker compose run --rm k6 run -e SCENARIO=pool /scripts/k6.js
// Сценарии: pool, pool_closed, dependency, leak.
// Частоту и длительность можно переопределить: -e RATE=100 -e DURATION=2m

import http from 'k6/http';

const BASE = __ENV.BASE_URL || 'http://localhost:8003';
const SCENARIO = __ENV.SCENARIO || 'pool';
const RATE = Number(__ENV.RATE || 0);
const DURATION = __ENV.DURATION || '1m';

// Открытая модель: запросы приходят с фиксированной частотой,
// даже если сервис не успевает отвечать (как реальные пользователи).
function openModel(exec, defaultRate) {
  return {
    executor: 'constant-arrival-rate',
    exec,
    rate: RATE || defaultRate,
    timeUnit: '1s',
    duration: DURATION,
    preAllocatedVUs: 50,
    maxVUs: 500,
  };
}

const scenarios = {
  pool: openModel('listUsers', 50),
  // Закрытая модель для сравнения: 10 «пользователей», каждый ждёт ответа
  // перед следующим запросом. Когда сервис тормозит, нагрузка сама падает.
  pool_closed: { executor: 'constant-vus', exec: 'listUsers', vus: 10, duration: DURATION },
  dependency: openModel('callDependency', 20),
  leak: openModel('leak', 20),
};

if (!scenarios[SCENARIO]) {
  throw new Error(`Неизвестный SCENARIO=${SCENARIO}. Доступны: ${Object.keys(scenarios).join(', ')}`);
}

export const options = {
  scenarios: { [SCENARIO]: scenarios[SCENARIO] },
  thresholds: {
    http_req_duration: ['p(99)<500'],
    http_req_failed: ['rate<0.01'],
  },
  summaryTrendStats: ['avg', 'p(50)', 'p(95)', 'p(99)', 'max'],
};

export function listUsers() {
  http.get(`${BASE}/users/`, { tags: { name: 'GET /users/' } });
}

export function callDependency() {
  http.get(`${BASE}/demo/dependency`, { tags: { name: 'GET /demo/dependency' } });
}

export function leak() {
  http.get(`${BASE}/demo/leak?kb=256`, { tags: { name: 'GET /demo/leak' } });
}
