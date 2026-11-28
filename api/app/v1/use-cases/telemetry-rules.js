// Regras do gêmeo digital: normaliza as leituras do contrato /get_s1 do Forzy e
// classifica com os MESMOS limites do fluxo de coleta Node-RED (nó "Saida esperada"),
// para que o dashboard daqui e a coleção Motor_Forzy concordem sobre o estado do motor.

// Rótulos aceitos por métrica: /get_s1 usa PT com inicial maiúscula; Motor_Forzy, minúsculas.
const METRIC_ALIASES = {
  temperature: ['Temperatura', 'temperatura'],
  velocity: ['Velocidade', 'velocidade'],
  acceleration: ['Aceleração', 'Aceleracao', 'aceleracao'],
};

const METRIC_LIMITS = {
  temperature: { label: 'Temperatura', attention: 75, alarm: 85 },
  velocity: { label: 'Velocidade', attention: 0.5, alarm: 1.0 },
  acceleration: { label: 'Aceleração', attention: 0.3, alarm: 0.6 },
};

const SEVERITY = { normal: 0, atencao: 1, alarme: 2 };

const ALERT_WORDING = { atencao: 'elevada', alarme: 'ALTA' };

const firstNumber = (source, aliases) => {
  const value = aliases.map((alias) => source?.[alias]).find((candidate) => candidate !== undefined && candidate !== null);
  const numeric = Number(value);
  return Number.isFinite(numeric) ? numeric : null;
};

export const readingsFrom = (body) => {
  const source = body?.dados1 ?? body;
  return Object.fromEntries(
    Object.entries(METRIC_ALIASES).map(([metric, aliases]) => [metric, firstNumber(source, aliases)]),
  );
};

export const hasAnyReading = (readings) => Object.values(readings).some((value) => value !== null);

const levelOf = (value, limits) => {
  const isUnknown = value === null;
  if (isUnknown) return 'normal';

  const isAlarm = value >= limits.alarm;
  if (isAlarm) return 'alarme';

  const isAttention = value >= limits.attention;
  if (isAttention) return 'atencao';

  return 'normal';
};

export const worstLevel = (levels) =>
  levels.reduce((worst, level) => (SEVERITY[level] > SEVERITY[worst] ? level : worst), 'normal');

const average = (values) => {
  const known = values.filter((value) => value !== null);
  const hasKnown = known.length > 0;
  if (!hasKnown) return null;

  return Number((known.reduce((sum, value) => sum + value, 0) / known.length).toFixed(3));
};

// S1 e S2 medem o mesmo motor: valor do motor = média; nível e estado = o pior dos sensores.
export const combineSensors = (sensors) => {
  const metrics = Object.keys(METRIC_LIMITS);
  return {
    readings: Object.fromEntries(metrics.map((metric) => [metric, average(sensors.map((sensor) => sensor.readings[metric]))])),
    levels: Object.fromEntries(metrics.map((metric) => [metric, worstLevel(sensors.map((sensor) => sensor.levels[metric]))])),
    status: worstLevel(sensors.map((sensor) => sensor.status)),
    alerts: sensors.flatMap((sensor) => sensor.alerts.map((alert) => `S${sensor.sensor} · ${alert}`)),
  };
};

export const evaluate = (readings) => {
  const levels = Object.fromEntries(
    Object.entries(METRIC_LIMITS).map(([metric, limits]) => [metric, levelOf(readings[metric], limits)]),
  );

  const status = Object.values(levels).reduce(
    (worst, level) => (SEVERITY[level] > SEVERITY[worst] ? level : worst),
    'normal',
  );

  const alerts = Object.entries(levels)
    .filter(([, level]) => level !== 'normal')
    .map(([metric, level]) => `${METRIC_LIMITS[metric].label} ${ALERT_WORDING[level]}: ${readings[metric]}`);

  return { status, levels, alerts };
};
